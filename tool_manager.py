"""
Tool Manager for CodePilot Agent
Handles all tool implementations based on Agent Tools v1.0.json configuration
"""

import os
import re
import json
import subprocess
import asyncio
from typing import Dict, List, Any, Optional, Union
from pathlib import Path
import logging
from dataclasses import dataclass
from abc import ABC, abstractmethod

# For file operations
import shutil
import tempfile
import mimetypes

# For search operations
import fnmatch
from concurrent.futures import ThreadPoolExecutor


@dataclass
class ToolResult:
    """Result of a tool execution"""
    success: bool
    data: Any
    error: Optional[str] = None
    execution_time: Optional[float] = None


class BaseTool(ABC):
    """Base class for all tools"""
    
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
        self.logger = logging.getLogger(f"tool.{name}")
        
    @abstractmethod
    def execute(self, **kwargs) -> ToolResult:
        """Execute the tool with given parameters"""
        pass
        
    def validate_parameters(self, params: Dict[str, Any], required: List[str]) -> bool:
        """Validate that required parameters are present"""
        missing = [param for param in required if param not in params]
        if missing:
            self.logger.error(f"Missing required parameters: {missing}")
            return False
        return True


class CodebaseSearchTool(BaseTool):
    """Semantic search tool for finding relevant code snippets"""
    
    def __init__(self):
        super().__init__("codebase_search", "Find snippets of code from the codebase most relevant to the search query")
        
    def execute(self, query: str, target_directories: Optional[List[str]] = None, 
                explanation: Optional[str] = None) -> ToolResult:
        """
        Execute semantic search across the codebase
        
        Args:
            query: Search query
            target_directories: Optional list of directories to search
            explanation: Optional explanation of why this search is being performed
        """
        try:
            self.logger.info(f"Searching codebase for: {query}")
            
            # Get search directories
            search_dirs = target_directories or ["."]
            results = []
            
            # Perform search in each directory
            for directory in search_dirs:
                if os.path.exists(directory):
                    dir_results = self._search_directory(directory, query)
                    results.extend(dir_results)
                    
            # Rank and return results
            ranked_results = self._rank_results(results, query)
            
            return ToolResult(
                success=True,
                data={
                    "query": query,
                    "results": ranked_results[:10],  # Top 10 results
                    "total_found": len(results)
                }
            )
            
        except Exception as e:
            return ToolResult(success=False, error=str(e))
            
    def _search_directory(self, directory: str, query: str) -> List[Dict[str, Any]]:
        """Search for query in a specific directory"""
        results = []
        query_words = query.lower().split()
        
        for root, dirs, files in os.walk(directory):
            # Skip hidden directories and common build/cache directories
            dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ['node_modules', '__pycache__', '.git']]
            
            for file in files:
                if self._is_searchable_file(file):
                    file_path = os.path.join(root, file)
                    file_results = self._search_file(file_path, query_words)
                    results.extend(file_results)
                    
        return results
        
    def _search_file(self, file_path: str, query_words: List[str]) -> List[Dict[str, Any]]:
        """Search for query words in a specific file"""
        results = []
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                lines = f.readlines()
                
            for i, line in enumerate(lines):
                line_lower = line.lower()
                score = sum(1 for word in query_words if word in line_lower)
                
                if score > 0:
                    # Get context around the match
                    start_line = max(0, i - 2)
                    end_line = min(len(lines), i + 3)
                    context = ''.join(lines[start_line:end_line])
                    
                    results.append({
                        "file_path": file_path,
                        "line_number": i + 1,
                        "content": line.strip(),
                        "context": context.strip(),
                        "score": score
                    })
                    
        except Exception as e:
            self.logger.warning(f"Error searching file {file_path}: {e}")
            
        return results
        
    def _is_searchable_file(self, filename: str) -> bool:
        """Check if file should be included in search"""
        searchable_extensions = {
            '.py', '.js', '.ts', '.java', '.cpp', '.c', '.h', '.hpp',
            '.cs', '.php', '.rb', '.go', '.rs', '.swift', '.kt',
            '.html', '.css', '.scss', '.less', '.vue', '.jsx', '.tsx',
            '.txt', '.md', '.rst', '.yaml', '.yml', '.json', '.xml',
            '.sql', '.sh', '.bat', '.ps1', '.dockerfile', '.makefile'
        }
        
        ext = os.path.splitext(filename)[1].lower()
        return ext in searchable_extensions
        
    def _rank_results(self, results: List[Dict[str, Any]], query: str) -> List[Dict[str, Any]]:
        """Rank search results by relevance"""
        # Sort by score (descending) and then by file path
        return sorted(results, key=lambda x: (-x['score'], x['file_path']))


class ReadFileTool(BaseTool):
    """Tool for reading file contents"""
    
    def __init__(self):
        super().__init__("read_file", "Read the contents of a file")
        
    def execute(self, target_file: str, should_read_entire_file: bool = False,
                start_line_one_indexed: int = 1, end_line_one_indexed_inclusive: Optional[int] = None) -> ToolResult:
        """
        Read file contents with line range support
        
        Args:
            target_file: Path to the file to read
            should_read_entire_file: Whether to read the entire file
            start_line_one_indexed: Starting line number (1-indexed)
            end_line_one_indexed_inclusive: Ending line number (1-indexed, inclusive)
        """
        try:
            if not os.path.exists(target_file):
                return ToolResult(success=False, error=f"File not found: {target_file}")
                
            with open(target_file, 'r', encoding='utf-8', errors='ignore') as f:
                lines = f.readlines()
                
            total_lines = len(lines)
            
            if should_read_entire_file:
                content = ''.join(lines)
                return ToolResult(
                    success=True,
                    data={
                        "file_path": target_file,
                        "content": content,
                        "total_lines": total_lines,
                        "lines_read": f"1-{total_lines}"
                    }
                )
            else:
                # Handle line range
                start_idx = max(0, start_line_one_indexed - 1)
                end_idx = min(total_lines, end_line_one_indexed_inclusive or total_lines)
                
                selected_lines = lines[start_idx:end_idx]
                content = ''.join(selected_lines)
                
                # Provide summary of excluded lines
                summary_parts = []
                if start_idx > 0:
                    summary_parts.append(f"Lines 1-{start_idx}: [Content excluded]")
                if end_idx < total_lines:
                    summary_parts.append(f"Lines {end_idx + 1}-{total_lines}: [Content excluded]")
                    
                return ToolResult(
                    success=True,
                    data={
                        "file_path": target_file,
                        "content": content,
                        "total_lines": total_lines,
                        "lines_read": f"{start_line_one_indexed}-{end_idx}",
                        "summary": "\n".join(summary_parts) if summary_parts else None
                    }
                )
                
        except Exception as e:
            return ToolResult(success=False, error=str(e))


class EditFileTool(BaseTool):
    """Tool for editing files"""
    
    def __init__(self):
        super().__init__("edit_file", "Propose an edit to an existing file or create a new file")
        
    def execute(self, target_file: str, instructions: str, code_edit: str) -> ToolResult:
        """
        Edit a file with the provided code changes
        
        Args:
            target_file: Path to the file to edit
            instructions: Instructions describing the edit
            code_edit: The code changes to apply
        """
        try:
            self.logger.info(f"Editing file: {target_file}")
            self.logger.info(f"Instructions: {instructions}")
            
            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(target_file), exist_ok=True)
            
            # Apply the edit
            if os.path.exists(target_file):
                # Edit existing file
                with open(target_file, 'r', encoding='utf-8') as f:
                    original_content = f.read()
                    
                # Apply the code edit (this is simplified - real implementation would be more sophisticated)
                new_content = self._apply_edit(original_content, code_edit)
            else:
                # Create new file
                new_content = code_edit
                
            # Write the new content
            with open(target_file, 'w', encoding='utf-8') as f:
                f.write(new_content)
                
            return ToolResult(
                success=True,
                data={
                    "file_path": target_file,
                    "instructions": instructions,
                    "action": "edited" if os.path.exists(target_file) else "created"
                }
            )
            
        except Exception as e:
            return ToolResult(success=False, error=str(e))
            
    def _apply_edit(self, original: str, edit: str) -> str:
        """Apply edit to original content"""
        # This is a simplified implementation
        # Real implementation would parse "// ... existing code ..." markers
        if "// ... existing code ..." in edit:
            # Handle structured edits
            return self._apply_structured_edit(original, edit)
        else:
            # Replace entire content
            return edit
            
    def _apply_structured_edit(self, original: str, edit: str) -> str:
        """Apply structured edit with existing code markers"""
        # This would implement the sophisticated edit parsing
        # For now, return the edit as-is
        return edit.replace("// ... existing code ...", "")


class ListDirTool(BaseTool):
    """Tool for listing directory contents"""
    
    def __init__(self):
        super().__init__("list_dir", "List the contents of a directory")
        
    def execute(self, relative_workspace_path: str = ".", explanation: Optional[str] = None) -> ToolResult:
        """
        List directory contents
        
        Args:
            relative_workspace_path: Path relative to workspace root
            explanation: Optional explanation
        """
        try:
            path = os.path.abspath(relative_workspace_path)
            
            if not os.path.exists(path):
                return ToolResult(success=False, error=f"Directory not found: {path}")
                
            if not os.path.isdir(path):
                return ToolResult(success=False, error=f"Path is not a directory: {path}")
                
            items = []
            for item in sorted(os.listdir(path)):
                item_path = os.path.join(path, item)
                is_dir = os.path.isdir(item_path)
                items.append({
                    "name": item + ("/" if is_dir else ""),
                    "type": "directory" if is_dir else "file",
                    "path": item_path
                })
                
            return ToolResult(
                success=True,
                data={
                    "path": path,
                    "items": items,
                    "count": len(items)
                }
            )
            
        except Exception as e:
            return ToolResult(success=False, error=str(e))


class GrepSearchTool(BaseTool):
    """Tool for exact text/regex searches"""
    
    def __init__(self):
        super().__init__("grep_search", "Run fast, exact regex searches over text files")
        
    def execute(self, pattern: str, include_patterns: Optional[List[str]] = None,
                exclude_patterns: Optional[List[str]] = None, max_results: int = 50) -> ToolResult:
        """
        Search for exact patterns in files
        
        Args:
            pattern: Regex pattern to search for
            include_patterns: File patterns to include
            exclude_patterns: File patterns to exclude
            max_results: Maximum number of results
        """
        try:
            self.logger.info(f"Grep search for pattern: {pattern}")
            
            # Compile regex pattern
            regex = re.compile(pattern, re.MULTILINE | re.IGNORECASE)
            
            results = []
            files_searched = 0
            
            # Walk through directory tree
            for root, dirs, files in os.walk("."):
                # Skip hidden directories
                dirs[:] = [d for d in dirs if not d.startswith('.')]
                
                for file in files:
                    if len(results) >= max_results:
                        break
                        
                    file_path = os.path.join(root, file)
                    
                    # Apply include/exclude patterns
                    if not self._should_search_file(file_path, include_patterns, exclude_patterns):
                        continue
                        
                    # Search file
                    file_results = self._search_file_regex(file_path, regex)
                    results.extend(file_results)
                    files_searched += 1
                    
                if len(results) >= max_results:
                    break
                    
            return ToolResult(
                success=True,
                data={
                    "pattern": pattern,
                    "results": results[:max_results],
                    "files_searched": files_searched,
                    "total_matches": len(results)
                }
            )
            
        except Exception as e:
            return ToolResult(success=False, error=str(e))
            
    def _should_search_file(self, file_path: str, include_patterns: Optional[List[str]], 
                           exclude_patterns: Optional[List[str]]) -> bool:
        """Check if file should be searched based on patterns"""
        # Check include patterns
        if include_patterns:
            if not any(fnmatch.fnmatch(file_path, pattern) for pattern in include_patterns):
                return False
                
        # Check exclude patterns
        if exclude_patterns:
            if any(fnmatch.fnmatch(file_path, pattern) for pattern in exclude_patterns):
                return False
                
        # Check if file is text-like
        try:
            mime_type, _ = mimetypes.guess_type(file_path)
            if mime_type and not mime_type.startswith('text'):
                return False
        except:
            pass
            
        return True
        
    def _search_file_regex(self, file_path: str, regex: re.Pattern) -> List[Dict[str, Any]]:
        """Search for regex pattern in file"""
        results = []
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                
            for match in regex.finditer(content):
                # Find line number
                line_start = content.rfind('\n', 0, match.start()) + 1
                line_end = content.find('\n', match.end())
                if line_end == -1:
                    line_end = len(content)
                    
                line_content = content[line_start:line_end]
                line_number = content[:match.start()].count('\n') + 1
                
                results.append({
                    "file_path": file_path,
                    "line_number": line_number,
                    "match": match.group(0),
                    "line_content": line_content,
                    "start_pos": match.start(),
                    "end_pos": match.end()
                })
                
        except Exception as e:
            self.logger.warning(f"Error searching file {file_path}: {e}")
            
        return results


class TerminalCommandTool(BaseTool):
    """Tool for running terminal commands"""
    
    def __init__(self):
        super().__init__("run_terminal_cmd", "Execute terminal commands")
        self.safe_mode = True  # Enable safety checks
        
    def execute(self, command: str, working_directory: Optional[str] = None,
                is_background: bool = False, timeout: int = 300) -> ToolResult:
        """
        Execute a terminal command
        
        Args:
            command: Command to execute
            working_directory: Working directory for command
            is_background: Whether to run in background
            timeout: Command timeout in seconds
        """
        try:
            # Safety checks
            if self.safe_mode and not self._is_safe_command(command):
                return ToolResult(success=False, error=f"Command not allowed in safe mode: {command}")
                
            self.logger.info(f"Executing command: {command}")
            
            # Set working directory
            cwd = working_directory or os.getcwd()
            
            if is_background:
                # Start background process
                process = subprocess.Popen(
                    command,
                    shell=True,
                    cwd=cwd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True
                )
                
                return ToolResult(
                    success=True,
                    data={
                        "command": command,
                        "pid": process.pid,
                        "background": True,
                        "status": "started"
                    }
                )
            else:
                # Run synchronously
                result = subprocess.run(
                    command,
                    shell=True,
                    cwd=cwd,
                    capture_output=True,
                    text=True,
                    timeout=timeout
                )
                
                return ToolResult(
                    success=result.returncode == 0,
                    data={
                        "command": command,
                        "return_code": result.returncode,
                        "stdout": result.stdout,
                        "stderr": result.stderr,
                        "cwd": cwd
                    },
                    error=result.stderr if result.returncode != 0 else None
                )
                
        except subprocess.TimeoutExpired:
            return ToolResult(success=False, error=f"Command timed out after {timeout} seconds")
        except Exception as e:
            return ToolResult(success=False, error=str(e))
            
    def _is_safe_command(self, command: str) -> bool:
        """Check if command is safe to execute"""
        dangerous_commands = [
            'rm -rf', 'del /f', 'format', 'mkfs',
            'dd if=', 'shutdown', 'reboot', 'halt',
            'sudo rm', 'sudo dd', 'chmod 777'
        ]
        
        command_lower = command.lower()
        return not any(dangerous in command_lower for dangerous in dangerous_commands)


class ToolManager:
    """Manages all available tools for the CodePilot agent"""
    
    def __init__(self):
        self.logger = logging.getLogger("tool_manager")
        self.tools: Dict[str, BaseTool] = {}
        self.executor = ThreadPoolExecutor(max_workers=4)
        
        # Initialize all tools
        self._initialize_tools()
        
    def _initialize_tools(self):
        """Initialize all available tools"""
        tools = [
            CodebaseSearchTool(),
            ReadFileTool(),
            EditFileTool(),
            ListDirTool(),
            GrepSearchTool(),
            TerminalCommandTool()
        ]
        
        for tool in tools:
            self.tools[tool.name] = tool
            self.logger.info(f"Registered tool: {tool.name}")
            
    def get_tool(self, name: str) -> Optional[BaseTool]:
        """Get a tool by name"""
        return self.tools.get(name)
        
    def list_tools(self) -> List[str]:
        """List all available tool names"""
        return list(self.tools.keys())
        
    def execute_tool(self, name: str, **kwargs) -> ToolResult:
        """Execute a tool with given parameters"""
        tool = self.get_tool(name)
        if not tool:
            return ToolResult(success=False, error=f"Tool not found: {name}")
            
        try:
            return tool.execute(**kwargs)
        except Exception as e:
            self.logger.error(f"Error executing tool {name}: {e}")
            return ToolResult(success=False, error=str(e))
            
    async def execute_tool_async(self, name: str, **kwargs) -> ToolResult:
        """Execute a tool asynchronously"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(self.executor, self.execute_tool, name, **kwargs)
        
    def execute_parallel_tools(self, tool_calls: List[Dict[str, Any]]) -> List[ToolResult]:
        """Execute multiple tools in parallel"""
        futures = []
        
        for call in tool_calls:
            future = self.executor.submit(
                self.execute_tool,
                call["name"],
                **call.get("parameters", {})
            )
            futures.append(future)
            
        results = []
        for future in futures:
            try:
                result = future.result(timeout=30)  # 30 second timeout
                results.append(result)
            except Exception as e:
                results.append(ToolResult(success=False, error=str(e)))
                
        return results
        
    def get_tool_schemas(self) -> Dict[str, Dict[str, Any]]:
        """Get schemas for all tools (for tool calling)"""
        schemas = {}
        
        # This would load from Agent Tools v1.0.json
        # For now, return basic schemas
        for name, tool in self.tools.items():
            schemas[name] = {
                "name": name,
                "description": tool.description,
                "parameters": self._get_tool_parameters(tool)
            }
            
        return schemas
        
    def _get_tool_parameters(self, tool: BaseTool) -> Dict[str, Any]:
        """Extract parameter schema for a tool"""
        # This would use inspection or predefined schemas
        # Simplified implementation
        return {"type": "object", "properties": {}}
        
    def shutdown(self):
        """Shutdown the tool manager"""
        self.executor.shutdown(wait=True)
        self.logger.info("Tool manager shutdown complete")


# Example usage
if __name__ == "__main__":
    # Test the tool manager
    manager = ToolManager()
    
    print("Available tools:")
    for tool_name in manager.list_tools():
        print(f"  - {tool_name}")
        
    # Test codebase search
    result = manager.execute_tool("codebase_search", query="class definition", target_directories=["."])
    print(f"\nSearch result: {result.success}")
    if result.success:
        print(f"Found {result.data['total_found']} matches")
        
    manager.shutdown()
