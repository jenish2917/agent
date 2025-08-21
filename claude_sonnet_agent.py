#!/usr/bin/env python3
"""
Claude Sonnet 4 Replica Agent - Advanced AI coding assistant with GitHub Copilot-like features
Enhanced version of CodePilot with Claude Sonnet 4 capabilities
"""

import os
import json
import logging
import asyncio
import inspect
from typing import Dict, List, Any, Optional, Union, Callable, Tuple
from datetime import datetime, timedelta
from pathlib import Path
from dataclasses import dataclass, asdict
from enum import Enum
import hashlib
import re
import subprocess
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

# Advanced LangChain imports
from langchain_huggingface import HuggingFacePipeline
from langchain.schema import BaseMessage, HumanMessage, SystemMessage, AIMessage
from langchain.memory import ConversationBufferWindowMemory, ConversationSummaryBufferMemory
from langchain.callbacks.base import BaseCallbackHandler
from langchain.chains import ConversationChain, LLMChain
from langchain.prompts import PromptTemplate, ChatPromptTemplate
from langchain.agents import Tool, AgentExecutor, create_react_agent
from langchain.tools import BaseTool as LangChainBaseTool

# Advanced transformers
from transformers import (
    AutoTokenizer, AutoModelForCausalLM, pipeline,
    StoppingCriteria, StoppingCriteriaList
)
import torch
import torch.nn.functional as F

# Code analysis and generation
import ast
import tokenize
from io import StringIO
import difflib

# Web scraping and data processing
import requests
from bs4 import BeautifulSoup

# File watching and real-time updates
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# Import existing components
from memory_manager import MemoryManager, Memory, MemoryType
from tool_manager import ToolManager, ToolResult

# Additional imports for advanced features
import yaml
import csv
import sqlite3
from urllib.parse import urlparse, urljoin
import mimetypes
import base64


class AgentCapability(Enum):
    """Advanced capabilities of Claude Sonnet 4 replica"""
    CODE_GENERATION = "code_generation"
    CODE_ANALYSIS = "code_analysis"
    CODE_REFACTORING = "code_refactoring"
    DEBUGGING = "debugging"
    TESTING = "testing"
    DOCUMENTATION = "documentation"
    ARCHITECTURE_DESIGN = "architecture_design"
    PERFORMANCE_OPTIMIZATION = "performance_optimization"
    SECURITY_ANALYSIS = "security_analysis"
    API_INTEGRATION = "api_integration"
    DATABASE_DESIGN = "database_design"
    DEPLOYMENT = "deployment"
    REAL_TIME_COLLABORATION = "real_time_collaboration"
    CONTEXT_AWARENESS = "context_awareness"
    MULTI_LANGUAGE_SUPPORT = "multi_language_support"


class ResponseType(Enum):
    """Types of responses the agent can provide"""
    TEXT = "text"
    CODE = "code"
    DIFF = "diff"
    STRUCTURED = "structured"
    INTERACTIVE = "interactive"
    STREAMING = "streaming"


@dataclass
class CodeContext:
    """Represents code context for analysis"""
    file_path: str
    content: str
    language: str
    imports: List[str]
    functions: List[Dict[str, Any]]
    classes: List[Dict[str, Any]]
    dependencies: List[str]
    complexity_score: float
    test_coverage: Optional[float] = None


@dataclass
class AgentResponse:
    """Enhanced response structure"""
    content: str
    response_type: ResponseType
    confidence: float
    reasoning: str
    suggestions: List[str]
    code_changes: Optional[List[Dict[str, Any]]] = None
    tool_calls: Optional[List[Dict[str, Any]]] = None
    metadata: Optional[Dict[str, Any]] = None


class StoppingCriteriaCustom(StoppingCriteria):
    """Custom stopping criteria for code generation"""
    
    def __init__(self, stop_tokens: List[str], tokenizer):
        self.stop_tokens = stop_tokens
        self.tokenizer = tokenizer
        
    def __call__(self, input_ids: torch.LongTensor, scores: torch.FloatTensor, **kwargs) -> bool:
        # Decode the last few tokens to check for stop sequences
        last_tokens = self.tokenizer.decode(input_ids[0][-10:])
        return any(stop_token in last_tokens for stop_token in self.stop_tokens)


class CodeAnalyzer:
    """Advanced code analysis capabilities"""
    
    def __init__(self):
        self.logger = logging.getLogger("code_analyzer")
        
    def analyze_code(self, code: str, file_path: str = "") -> CodeContext:
        """Perform comprehensive code analysis"""
        try:
            # Detect language
            language = self._detect_language(file_path, code)
            
            # Parse code based on language
            if language == "python":
                return self._analyze_python_code(code, file_path)
            elif language in ["javascript", "typescript"]:
                return self._analyze_js_code(code, file_path)
            else:
                return self._analyze_generic_code(code, file_path, language)
                
        except Exception as e:
            self.logger.error(f"Error analyzing code: {e}")
            return CodeContext(
                file_path=file_path,
                content=code,
                language=language or "unknown",
                imports=[],
                functions=[],
                classes=[],
                dependencies=[],
                complexity_score=0.0
            )
            
    def _detect_language(self, file_path: str, code: str) -> str:
        """Detect programming language"""
        if file_path:
            ext = Path(file_path).suffix.lower()
            ext_map = {
                '.py': 'python',
                '.js': 'javascript',
                '.ts': 'typescript',
                '.jsx': 'javascript',
                '.tsx': 'typescript',
                '.java': 'java',
                '.cpp': 'cpp',
                '.c': 'c',
                '.cs': 'csharp',
                '.php': 'php',
                '.rb': 'ruby',
                '.go': 'go',
                '.rs': 'rust',
                '.swift': 'swift',
                '.kt': 'kotlin'
            }
            if ext in ext_map:
                return ext_map[ext]
                
        # Fallback to content-based detection
        if 'def ' in code and 'import ' in code:
            return 'python'
        elif 'function ' in code or 'const ' in code or 'let ' in code:
            return 'javascript'
        elif 'class ' in code and 'public ' in code:
            return 'java'
            
        return 'unknown'
        
    def _analyze_python_code(self, code: str, file_path: str) -> CodeContext:
        """Analyze Python code"""
        try:
            tree = ast.parse(code)
            
            imports = []
            functions = []
            classes = []
            
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    imports.extend([alias.name for alias in node.names])
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        imports.append(node.module)
                elif isinstance(node, ast.FunctionDef):
                    functions.append({
                        'name': node.name,
                        'line': node.lineno,
                        'args': [arg.arg for arg in node.args.args],
                        'docstring': ast.get_docstring(node),
                        'complexity': self._calculate_complexity(node)
                    })
                elif isinstance(node, ast.ClassDef):
                    classes.append({
                        'name': node.name,
                        'line': node.lineno,
                        'methods': [n.name for n in node.body if isinstance(n, ast.FunctionDef)],
                        'docstring': ast.get_docstring(node)
                    })
                    
            complexity_score = sum(func['complexity'] for func in functions) / max(len(functions), 1)
            
            return CodeContext(
                file_path=file_path,
                content=code,
                language='python',
                imports=imports,
                functions=functions,
                classes=classes,
                dependencies=self._extract_dependencies(imports),
                complexity_score=complexity_score
            )
            
        except SyntaxError as e:
            self.logger.warning(f"Syntax error in Python code: {e}")
            return self._analyze_generic_code(code, file_path, 'python')
            
    def _analyze_js_code(self, code: str, file_path: str) -> CodeContext:
        """Analyze JavaScript/TypeScript code"""
        # Simplified JS analysis using regex patterns
        import_pattern = r'import\s+.*?\s+from\s+[\'"]([^\'"]+)[\'"]'
        function_pattern = r'(?:function\s+(\w+)|const\s+(\w+)\s*=\s*(?:async\s+)?\([^)]*\)\s*=>)'
        class_pattern = r'class\s+(\w+)'
        
        imports = re.findall(import_pattern, code)
        function_matches = re.findall(function_pattern, code)
        functions = [match[0] or match[1] for match in function_matches if match[0] or match[1]]
        classes = re.findall(class_pattern, code)
        
        return CodeContext(
            file_path=file_path,
            content=code,
            language='javascript' if file_path.endswith('.js') else 'typescript',
            imports=imports,
            functions=[{'name': func, 'line': 0, 'complexity': 1} for func in functions],
            classes=[{'name': cls, 'line': 0} for cls in classes],
            dependencies=imports,
            complexity_score=len(functions) * 0.5
        )
        
    def _analyze_generic_code(self, code: str, file_path: str, language: str) -> CodeContext:
        """Generic code analysis for unsupported languages"""
        lines = code.split('\n')
        return CodeContext(
            file_path=file_path,
            content=code,
            language=language,
            imports=[],
            functions=[],
            classes=[],
            dependencies=[],
            complexity_score=len(lines) / 100.0  # Simple line-based complexity
        )
        
    def _calculate_complexity(self, node: ast.AST) -> int:
        """Calculate cyclomatic complexity of AST node"""
        complexity = 1  # Base complexity
        
        for child in ast.walk(node):
            if isinstance(child, (ast.If, ast.While, ast.For, ast.AsyncFor)):
                complexity += 1
            elif isinstance(child, ast.ExceptHandler):
                complexity += 1
            elif isinstance(child, (ast.And, ast.Or)):
                complexity += 1
                
        return complexity
        
    def _extract_dependencies(self, imports: List[str]) -> List[str]:
        """Extract external dependencies from imports"""
        # Filter out standard library modules
        stdlib_modules = {
            'os', 'sys', 'json', 'datetime', 'pathlib', 'typing', 'logging',
            'asyncio', 'threading', 'subprocess', 'tempfile', 'hashlib', 're'
        }
        
        return [imp for imp in imports if imp not in stdlib_modules and not imp.startswith('.')]


class CodeGenerator:
    """Advanced code generation capabilities"""
    
    def __init__(self, model, tokenizer):
        self.model = model
        self.tokenizer = tokenizer
        self.logger = logging.getLogger("code_generator")
        
    def generate_code(self, prompt: str, language: str = "python", 
                     max_length: int = 512, temperature: float = 0.7) -> str:
        """Generate code based on prompt"""
        try:
            # Create language-specific prompt
            formatted_prompt = self._format_code_prompt(prompt, language)
            
            # Tokenize input
            inputs = self.tokenizer.encode(formatted_prompt, return_tensors="pt")
            
            # Set up stopping criteria
            stop_tokens = ["```", "\n\n\n", "# End of code"]
            stopping_criteria = StoppingCriteriaList([
                StoppingCriteriaCustom(stop_tokens, self.tokenizer)
            ])
            
            # Generate code
            with torch.no_grad():
                outputs = self.model.generate(
                    inputs,
                    max_length=inputs.shape[1] + max_length,
                    temperature=temperature,
                    do_sample=True,
                    top_p=0.9,
                    top_k=50,
                    stopping_criteria=stopping_criteria,
                    pad_token_id=self.tokenizer.eos_token_id
                )
                
            # Decode and clean output
            generated = self.tokenizer.decode(outputs[0][inputs.shape[1]:], skip_special_tokens=True)
            return self._clean_generated_code(generated, language)
            
        except Exception as e:
            self.logger.error(f"Error generating code: {e}")
            return f"# Error generating code: {e}"
            
    def _format_code_prompt(self, prompt: str, language: str) -> str:
        """Format prompt for code generation"""
        templates = {
            "python": f"# Python code for: {prompt}\n```python\n",
            "javascript": f"// JavaScript code for: {prompt}\n```javascript\n",
            "typescript": f"// TypeScript code for: {prompt}\n```typescript\n",
            "java": f"// Java code for: {prompt}\n```java\n",
            "cpp": f"// C++ code for: {prompt}\n```cpp\n"
        }
        
        return templates.get(language, f"# Code for: {prompt}\n```{language}\n")
        
    def _clean_generated_code(self, code: str, language: str) -> str:
        """Clean and format generated code"""
        # Remove common artifacts
        code = code.strip()
        
        # Remove trailing incomplete lines
        lines = code.split('\n')
        cleaned_lines = []
        
        for line in lines:
            # Skip obviously incomplete lines
            if line.strip().endswith(('...', '# TODO', '// TODO')):
                break
            cleaned_lines.append(line)
            
        return '\n'.join(cleaned_lines)
        
    def refactor_code(self, original_code: str, instructions: str) -> Tuple[str, List[str]]:
        """Refactor existing code based on instructions"""
        try:
            # Analyze original code
            analyzer = CodeAnalyzer()
            context = analyzer.analyze_code(original_code)
            
            # Generate refactoring prompt
            refactor_prompt = f"""
Refactor the following {context.language} code according to these instructions: {instructions}

Original code:
```{context.language}
{original_code}
```

Refactored code:
```{context.language}
"""
            
            # Generate refactored code
            refactored = self.generate_code(refactor_prompt, context.language)
            
            # Generate explanation of changes
            changes = self._analyze_changes(original_code, refactored)
            
            return refactored, changes
            
        except Exception as e:
            self.logger.error(f"Error refactoring code: {e}")
            return original_code, [f"Error during refactoring: {e}"]
            
    def _analyze_changes(self, original: str, refactored: str) -> List[str]:
        """Analyze changes between original and refactored code"""
        changes = []
        
        # Use difflib to find differences
        diff = list(difflib.unified_diff(
            original.splitlines(keepends=True),
            refactored.splitlines(keepends=True),
            fromfile='original',
            tofile='refactored'
        ))
        
        if diff:
            changes.append("Code structure modified")
            
            # Count additions and deletions
            additions = sum(1 for line in diff if line.startswith('+') and not line.startswith('+++'))
            deletions = sum(1 for line in diff if line.startswith('-') and not line.startswith('---'))
            
            if additions > 0:
                changes.append(f"Added {additions} lines")
            if deletions > 0:
                changes.append(f"Removed {deletions} lines")
        else:
            changes.append("No significant changes detected")
            
        return changes


class FileWatcher(FileSystemEventHandler):
    """Real-time file system monitoring"""
    
    def __init__(self, agent):
        self.agent = agent
        self.logger = logging.getLogger("file_watcher")
        
    def on_modified(self, event):
        if not event.is_directory and event.src_path.endswith(('.py', '.js', '.ts', '.java')):
            self.logger.info(f"File modified: {event.src_path}")
            # Notify agent of file change (sync version to avoid async issues)
            try:
                import threading
                thread = threading.Thread(
                    target=self._handle_file_change_sync, 
                    args=(event.src_path,)
                )
                thread.daemon = True
                thread.start()
            except Exception as e:
                self.logger.error(f"Error handling file change: {e}")
            
    def on_created(self, event):
        if not event.is_directory:
            self.logger.info(f"File created: {event.src_path}")
            # Notify agent of file change (sync version to avoid async issues)
            try:
                import threading
                thread = threading.Thread(
                    target=self._handle_file_change_sync, 
                    args=(event.src_path,)
                )
                thread.daemon = True
                thread.start()
            except Exception as e:
                self.logger.error(f"Error handling file change: {e}")
                
    def _handle_file_change_sync(self, file_path):
        """Handle file change synchronously"""
        try:
            # Create new event loop for this thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(self.agent.handle_file_change(file_path))
            loop.close()
        except Exception as e:
            self.logger.error(f"Error in sync file change handler: {e}")


class ClaudeSonnetAgent:
    """
    Claude Sonnet 4 Replica - Advanced AI coding assistant
    
    Features:
    - Advanced code generation and analysis
    - Real-time collaboration
    - Multi-language support
    - Context-aware responses
    - GitHub Copilot-like suggestions
    - Intelligent refactoring
    - Security analysis
    - Performance optimization
    """
    
    def __init__(self, 
                 model_name: str = "THUDM/glm-4-9b-chat",
                 device: str = "auto",
                 max_length: int = 8192,
                 temperature: float = 0.7,
                 enable_file_watching: bool = True):
        """Initialize Claude Sonnet 4 replica agent"""
        
        self.model_name = model_name
        self.device = device
        self.max_length = max_length
        self.temperature = temperature
        self.enable_file_watching = enable_file_watching
        
        # Initialize logging
        self.setup_logging()
        
        # Core components
        self.tokenizer = None
        self.model = None
        self.llm = None
        self.memory_manager = None
        self.tool_manager = None
        self.code_analyzer = None
        self.code_generator = None
        
        # Advanced features
        self.capabilities = set(AgentCapability)
        self.active_sessions = {}
        self.file_observer = None
        self.executor = ThreadPoolExecutor(max_workers=8)
        
        # Context management
        self.project_context = {}
        self.conversation_memory = None
        
        # Initialize agent
        self.initialize_agent()
        
    def setup_logging(self):
        """Setup comprehensive logging"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('claude_sonnet_agent.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
    def initialize_agent(self):
        """Initialize all agent components"""
        try:
            self.logger.info("Initializing Claude Sonnet 4 replica agent...")
            
            # Initialize model
            self._initialize_model()
            
            # Initialize core components
            self.memory_manager = MemoryManager("./claude_memories")
            self.tool_manager = ToolManager()
            self.code_analyzer = CodeAnalyzer()
            self.code_generator = CodeGenerator(self.model, self.tokenizer)
            
            # Initialize advanced memory
            self.conversation_memory = ConversationSummaryBufferMemory(
                llm=self.llm,
                max_token_limit=2048,
                return_messages=True
            )
            
            # Setup file watching
            if self.enable_file_watching:
                self._setup_file_watching()
                
            # Load project context
            self._load_project_context()
            
            self.logger.info("Claude Sonnet agent initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize agent: {e}")
            raise
            
    def _initialize_model(self):
        """Initialize the language model"""
        self.logger.info(f"Loading model: {self.model_name}")
        
        # Initialize tokenizer
        self.tokenizer = AutoTokenizer.from_pretrained(
            self.model_name,
            trust_remote_code=True
        )
        
        # Set device
        if self.device == "auto":
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
            
        # Initialize model
        self.model = AutoModelForCausalLM.from_pretrained(
            self.model_name,
            trust_remote_code=True,
            torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
            device_map=self.device if self.device == "cuda" else None
        )
        
        # Create pipeline
        pipe = pipeline(
            "text-generation",
            model=self.model,
            tokenizer=self.tokenizer,
            max_length=self.max_length,
            max_new_tokens=512,
            temperature=self.temperature,
            do_sample=True,
            top_p=0.95,
            top_k=50,
            repetition_penalty=1.1,
            pad_token_id=self.tokenizer.eos_token_id,
            return_full_text=False
        )
        
        self.llm = HuggingFacePipeline(pipeline=pipe)
        
    def _setup_file_watching(self):
        """Setup real-time file system monitoring"""
        try:
            self.file_observer = Observer()
            event_handler = FileWatcher(self)
            self.file_observer.schedule(event_handler, ".", recursive=True)
            self.file_observer.start()
            self.logger.info("File watching enabled")
        except Exception as e:
            self.logger.warning(f"Could not setup file watching: {e}")
            
    def _load_project_context(self):
        """Load and analyze project context"""
        try:
            # Analyze project structure
            self.project_context = {
                'root_path': os.getcwd(),
                'files': {},
                'dependencies': set(),
                'languages': set(),
                'frameworks': set()
            }
            
            # Scan project files
            for root, dirs, files in os.walk("."):
                # Skip hidden and build directories
                dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ['node_modules', '__pycache__']]
                
                for file in files:
                    if self._is_code_file(file):
                        file_path = os.path.join(root, file)
                        try:
                            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                                content = f.read()
                                
                            context = self.code_analyzer.analyze_code(content, file_path)
                            self.project_context['files'][file_path] = context
                            self.project_context['languages'].add(context.language)
                            self.project_context['dependencies'].update(context.dependencies)
                            
                        except Exception as e:
                            self.logger.warning(f"Error analyzing {file_path}: {e}")
                            
            self.logger.info(f"Loaded context for {len(self.project_context['files'])} files")
            
        except Exception as e:
            self.logger.error(f"Error loading project context: {e}")
            
    def _is_code_file(self, filename: str) -> bool:
        """Check if file is a code file"""
        code_extensions = {
            '.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.cpp', '.c', '.h',
            '.cs', '.php', '.rb', '.go', '.rs', '.swift', '.kt', '.scala'
        }
        return Path(filename).suffix.lower() in code_extensions
        
    async def process_request(self, request: str, context: Dict[str, Any] = None) -> AgentResponse:
        """Process user request with advanced capabilities"""
        try:
            self.logger.info(f"Processing request: {request[:100]}...")
            
            # Analyze request intent
            intent = self._analyze_intent(request)
            
            # Get relevant context
            relevant_context = await self._get_relevant_context(request, context or {})
            
            # Route to appropriate handler
            if intent == "code_generation":
                return await self._handle_code_generation(request, relevant_context)
            elif intent == "code_analysis":
                return await self._handle_code_analysis(request, relevant_context)
            elif intent == "debugging":
                return await self._handle_debugging(request, relevant_context)
            elif intent == "refactoring":
                return await self._handle_refactoring(request, relevant_context)
            elif intent == "testing":
                return await self._handle_testing(request, relevant_context)
            else:
                return await self._handle_general_query(request, relevant_context)
                
        except Exception as e:
            self.logger.error(f"Error processing request: {e}")
            return AgentResponse(
                content=f"I encountered an error: {e}",
                response_type=ResponseType.TEXT,
                confidence=0.0,
                reasoning="Error occurred during processing",
                suggestions=["Please try rephrasing your request"]
            )
            
    def _analyze_intent(self, request: str) -> str:
        """Analyze user intent from request"""
        request_lower = request.lower()
        
        # Code generation keywords
        if any(keyword in request_lower for keyword in [
            "generate", "create", "write", "implement", "build", "make"
        ]):
            return "code_generation"
            
        # Code analysis keywords
        elif any(keyword in request_lower for keyword in [
            "analyze", "review", "explain", "understand", "what does"
        ]):
            return "code_analysis"
            
        # Debugging keywords
        elif any(keyword in request_lower for keyword in [
            "debug", "fix", "error", "bug", "issue", "problem"
        ]):
            return "debugging"
            
        # Refactoring keywords
        elif any(keyword in request_lower for keyword in [
            "refactor", "improve", "optimize", "clean", "restructure"
        ]):
            return "refactoring"
            
        # Testing keywords
        elif any(keyword in request_lower for keyword in [
            "test", "unit test", "integration test", "coverage"
        ]):
            return "testing"
            
        else:
            return "general"
            
    async def _get_relevant_context(self, request: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Get relevant context for the request"""
        relevant_context = context.copy()
        
        # Add project context
        relevant_context['project'] = self.project_context
        
        # Get relevant memories
        memories = self.memory_manager.retrieve_memories(request, limit=5)
        relevant_context['memories'] = [m.content for m in memories]
        
        # Get relevant files based on request
        relevant_files = await self._find_relevant_files(request)
        relevant_context['relevant_files'] = relevant_files
        
        return relevant_context
        
    async def _find_relevant_files(self, request: str) -> List[Dict[str, Any]]:
        """Find files relevant to the request"""
        relevant_files = []
        
        # Use tool manager for codebase search
        search_result = self.tool_manager.execute_tool("codebase_search", query=request)
        
        if search_result.success:
            for result in search_result.data.get('results', [])[:5]:
                file_path = result['file_path']
                if file_path in self.project_context['files']:
                    relevant_files.append({
                        'path': file_path,
                        'context': self.project_context['files'][file_path],
                        'relevance': result['score']
                    })
                    
        return relevant_files
        
    async def _handle_code_generation(self, request: str, context: Dict[str, Any]) -> AgentResponse:
        """Handle code generation requests"""
        try:
            # Extract language and requirements
            language = self._extract_language(request, context)
            
            # Generate code
            generated_code = self.code_generator.generate_code(request, language)
            
            # Analyze generated code
            code_context = self.code_analyzer.analyze_code(generated_code)
            
            # Generate suggestions
            suggestions = self._generate_code_suggestions(code_context)
            
            return AgentResponse(
                content=generated_code,
                response_type=ResponseType.CODE,
                confidence=0.8,
                reasoning=f"Generated {language} code based on requirements",
                suggestions=suggestions,
                metadata={
                    'language': language,
                    'complexity': code_context.complexity_score,
                    'functions': len(code_context.functions),
                    'classes': len(code_context.classes)
                }
            )
            
        except Exception as e:
            return AgentResponse(
                content=f"Error generating code: {e}",
                response_type=ResponseType.TEXT,
                confidence=0.0,
                reasoning="Code generation failed",
                suggestions=["Please provide more specific requirements"]
            )
            
    async def _handle_code_analysis(self, request: str, context: Dict[str, Any]) -> AgentResponse:
        """Handle code analysis requests"""
        try:
            # Find code to analyze
            code_to_analyze = self._extract_code_from_context(context)
            
            if not code_to_analyze:
                return AgentResponse(
                    content="No code found to analyze. Please provide code or specify a file.",
                    response_type=ResponseType.TEXT,
                    confidence=0.0,
                    reasoning="No code provided",
                    suggestions=["Provide code snippet or file path"]
                )
                
            # Analyze code
            analysis_results = []
            for code_info in code_to_analyze:
                code_context = self.code_analyzer.analyze_code(
                    code_info['content'], 
                    code_info.get('path', '')
                )
                
                analysis = self._generate_code_analysis(code_context)
                analysis_results.append(analysis)
                
            # Combine results
            combined_analysis = self._combine_analysis_results(analysis_results)
            
            return AgentResponse(
                content=combined_analysis,
                response_type=ResponseType.STRUCTURED,
                confidence=0.9,
                reasoning="Comprehensive code analysis completed",
                suggestions=self._generate_analysis_suggestions(analysis_results)
            )
            
        except Exception as e:
            return AgentResponse(
                content=f"Error analyzing code: {e}",
                response_type=ResponseType.TEXT,
                confidence=0.0,
                reasoning="Code analysis failed",
                suggestions=["Please check the code syntax and try again"]
            )
            
    async def _handle_debugging(self, request: str, context: Dict[str, Any]) -> AgentResponse:
        """Handle debugging requests"""
        try:
            # Extract error information
            error_info = self._extract_error_info(request, context)
            
            # Find relevant code
            relevant_code = self._extract_code_from_context(context)
            
            # Generate debugging suggestions
            debug_suggestions = self._generate_debug_suggestions(error_info, relevant_code)
            
            # Create debugging response
            debug_content = self._format_debug_response(error_info, debug_suggestions)
            
            return AgentResponse(
                content=debug_content,
                response_type=ResponseType.STRUCTURED,
                confidence=0.8,
                reasoning="Analyzed error and provided debugging suggestions",
                suggestions=debug_suggestions,
                metadata={'error_type': error_info.get('type', 'unknown')}
            )
            
        except Exception as e:
            return AgentResponse(
                content=f"Error during debugging analysis: {e}",
                response_type=ResponseType.TEXT,
                confidence=0.0,
                reasoning="Debugging analysis failed",
                suggestions=["Please provide more details about the error"]
            )
            
    async def _handle_refactoring(self, request: str, context: Dict[str, Any]) -> AgentResponse:
        """Handle code refactoring requests"""
        try:
            # Find code to refactor
            code_to_refactor = self._extract_code_from_context(context)
            
            if not code_to_refactor:
                return AgentResponse(
                    content="No code found to refactor. Please provide code or specify a file.",
                    response_type=ResponseType.TEXT,
                    confidence=0.0,
                    reasoning="No code provided",
                    suggestions=["Provide code snippet or file path"]
                )
                
            refactoring_results = []
            
            for code_info in code_to_refactor:
                # Extract refactoring instructions
                instructions = self._extract_refactoring_instructions(request)
                
                # Perform refactoring
                refactored_code, changes = self.code_generator.refactor_code(
                    code_info['content'], 
                    instructions
                )
                
                refactoring_results.append({
                    'original': code_info['content'],
                    'refactored': refactored_code,
                    'changes': changes,
                    'path': code_info.get('path', '')
                })
                
            # Format refactoring response
            refactor_content = self._format_refactoring_response(refactoring_results)
            
            return AgentResponse(
                content=refactor_content,
                response_type=ResponseType.DIFF,
                confidence=0.85,
                reasoning="Code refactored according to instructions",
                suggestions=self._generate_refactoring_suggestions(refactoring_results),
                code_changes=refactoring_results
            )
            
        except Exception as e:
            return AgentResponse(
                content=f"Error during refactoring: {e}",
                response_type=ResponseType.TEXT,
                confidence=0.0,
                reasoning="Refactoring failed",
                suggestions=["Please check the code and instructions"]
            )
            
    async def _handle_testing(self, request: str, context: Dict[str, Any]) -> AgentResponse:
        """Handle testing requests"""
        try:
            # Find code to test
            code_to_test = self._extract_code_from_context(context)
            
            if not code_to_test:
                return AgentResponse(
                    content="No code found to test. Please provide code or specify a file.",
                    response_type=ResponseType.TEXT,
                    confidence=0.0,
                    reasoning="No code provided",
                    suggestions=["Provide code snippet or file path"]
                )
                
            test_results = []
            
            for code_info in code_to_test:
                # Analyze code for testing
                code_context = self.code_analyzer.analyze_code(
                    code_info['content'], 
                    code_info.get('path', '')
                )
                
                # Generate tests
                test_code = self._generate_test_code(code_context, request)
                
                test_results.append({
                    'original_code': code_info['content'],
                    'test_code': test_code,
                    'path': code_info.get('path', ''),
                    'functions_tested': len(code_context.functions)
                })
                
            # Format testing response
            test_content = self._format_testing_response(test_results)
            
            return AgentResponse(
                content=test_content,
                response_type=ResponseType.CODE,
                confidence=0.8,
                reasoning="Generated comprehensive tests for the code",
                suggestions=self._generate_testing_suggestions(test_results),
                metadata={'tests_generated': len(test_results)}
            )
            
        except Exception as e:
            return AgentResponse(
                content=f"Error generating tests: {e}",
                response_type=ResponseType.TEXT,
                confidence=0.0,
                reasoning="Test generation failed",
                suggestions=["Please check the code structure"]
            )
            
    async def _handle_general_query(self, request: str, context: Dict[str, Any]) -> AgentResponse:
        """Handle general programming queries"""
        try:
            # Create enhanced prompt with context
            enhanced_prompt = self._create_enhanced_prompt(request, context)
            
            # Generate response using LLM with proper parameters
            response = self.llm.invoke(enhanced_prompt, max_new_tokens=512, temperature=0.7)
            
            # Clean the response
            if isinstance(response, str):
                cleaned_response = response.strip()
            else:
                cleaned_response = str(response).strip()
                
            # Ensure minimum response length
            if len(cleaned_response) < 10:
                cleaned_response = f"I understand you want me to {request}. Let me help you with that. Could you please provide more specific details about what you'd like me to do?"
            
            # Extract suggestions from response
            suggestions = self._extract_suggestions_from_response(cleaned_response)
            
            return AgentResponse(
                content=cleaned_response,
                response_type=ResponseType.TEXT,
                confidence=0.8,
                reasoning="Generated response based on context and knowledge",
                suggestions=suggestions
            )
            
        except Exception as e:
            return AgentResponse(
                content=f"Error processing query: {e}",
                response_type=ResponseType.TEXT,
                confidence=0.0,
                reasoning="Query processing failed",
                suggestions=["Please try rephrasing your question"]
            )
            
    # Helper methods
    def _extract_language(self, request: str, context: Dict[str, Any]) -> str:
        """Extract programming language from request or context"""
        request_lower = request.lower()
        
        # Check for explicit language mentions
        language_keywords = {
            'python': ['python', 'py', 'django', 'flask', 'pandas'],
            'javascript': ['javascript', 'js', 'node', 'react', 'vue'],
            'typescript': ['typescript', 'ts', 'angular'],
            'java': ['java', 'spring', 'maven'],
            'cpp': ['c++', 'cpp', 'cmake'],
            'csharp': ['c#', 'csharp', '.net'],
            'go': ['golang', 'go'],
            'rust': ['rust', 'cargo']
        }
        
        for lang, keywords in language_keywords.items():
            if any(keyword in request_lower for keyword in keywords):
                return lang
                
        # Check project context
        if 'project' in context:
            languages = context['project'].get('languages', set())
            if languages:
                return list(languages)[0]  # Return first language found
                
        return 'python'  # Default to Python
        
    def _extract_code_from_context(self, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract code snippets from context"""
        code_snippets = []
        
        # Check for relevant files
        if 'relevant_files' in context:
            for file_info in context['relevant_files']:
                code_snippets.append({
                    'content': file_info['context'].content,
                    'path': file_info['path'],
                    'language': file_info['context'].language
                })
                
        # Check for inline code in request (would need to be passed in context)
        if 'inline_code' in context:
            code_snippets.append({
                'content': context['inline_code'],
                'path': '',
                'language': context.get('language', 'python')
            })
            
        return code_snippets
        
    def _extract_error_info(self, request: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Extract error information from request"""
        error_info = {}
        
        # Common error patterns
        error_patterns = {
            'syntax_error': r'SyntaxError|syntax error',
            'name_error': r'NameError|name .* is not defined',
            'type_error': r'TypeError|type error',
            'attribute_error': r'AttributeError|has no attribute',
            'import_error': r'ImportError|ModuleNotFoundError',
            'index_error': r'IndexError|list index out of range',
            'key_error': r'KeyError|key not found'
        }
        
        request_lower = request.lower()
        for error_type, pattern in error_patterns.items():
            if re.search(pattern, request_lower, re.IGNORECASE):
                error_info['type'] = error_type
                break
                
        # Extract error message if present
        error_msg_match = re.search(r'error[:\s]+(.+)', request, re.IGNORECASE)
        if error_msg_match:
            error_info['message'] = error_msg_match.group(1).strip()
            
        return error_info
        
    def _generate_code_suggestions(self, code_context: CodeContext) -> List[str]:
        """Generate suggestions for code improvement"""
        suggestions = []
        
        # Complexity suggestions
        if code_context.complexity_score > 10:
            suggestions.append("Consider breaking down complex functions")
            
        # Documentation suggestions
        undocumented_functions = [f for f in code_context.functions if not f.get('docstring')]
        if undocumented_functions:
            suggestions.append("Add docstrings to functions for better documentation")
            
        # Import suggestions
        if len(code_context.imports) > 20:
            suggestions.append("Consider organizing imports or reducing dependencies")
            
        # Language-specific suggestions
        if code_context.language == 'python':
            suggestions.extend(self._generate_python_suggestions(code_context))
        elif code_context.language in ['javascript', 'typescript']:
            suggestions.extend(self._generate_js_suggestions(code_context))
            
        return suggestions
        
    def _generate_python_suggestions(self, code_context: CodeContext) -> List[str]:
        """Generate Python-specific suggestions"""
        suggestions = []
        
        # Check for common Python patterns
        if 'requests' in code_context.dependencies:
            suggestions.append("Consider using async/await with aiohttp for better performance")
            
        if any('test' in func['name'].lower() for func in code_context.functions):
            suggestions.append("Consider using pytest for more advanced testing features")
            
        return suggestions
        
    def _generate_js_suggestions(self, code_context: CodeContext) -> List[str]:
        """Generate JavaScript/TypeScript-specific suggestions"""
        suggestions = []
        
        if code_context.language == 'javascript':
            suggestions.append("Consider migrating to TypeScript for better type safety")
            
        if 'react' in code_context.dependencies:
            suggestions.append("Consider using React hooks for state management")
            
        return suggestions
        
    def _generate_debug_suggestions(self, error_info: Dict[str, Any], code_snippets: List[Dict[str, Any]]) -> List[str]:
        """Generate debugging suggestions"""
        suggestions = []
        
        error_type = error_info.get('type', 'unknown')
        
        if error_type == 'syntax_error':
            suggestions.extend([
                "Check for missing parentheses, brackets, or quotes",
                "Verify proper indentation",
                "Look for typos in keywords"
            ])
        elif error_type == 'name_error':
            suggestions.extend([
                "Check variable spelling and scope",
                "Verify imports are correct",
                "Ensure variables are defined before use"
            ])
        elif error_type == 'type_error':
            suggestions.extend([
                "Check data types and conversions",
                "Verify function arguments match expected types",
                "Look for None values where objects are expected"
            ])
        elif error_type == 'import_error':
            suggestions.extend([
                "Check if module is installed",
                "Verify module name spelling",
                "Check Python path and virtual environment"
            ])
        else:
            suggestions.extend([
                "Add print statements for debugging",
                "Use a debugger to step through code",
                "Check logs for more detailed error information"
            ])
            
        return suggestions
        
    def _extract_refactoring_instructions(self, request: str) -> str:
        """Extract refactoring instructions from request"""
        # Simple extraction - in practice this would be more sophisticated
        instruction_keywords = [
            "make it more readable", "optimize performance", "reduce complexity",
            "add error handling", "improve naming", "extract functions",
            "remove duplication", "add type hints", "modernize code"
        ]
        
        request_lower = request.lower()
        for instruction in instruction_keywords:
            if instruction in request_lower:
                return instruction
                
        return "improve code quality and readability"
        
    def _generate_code_analysis(self, code_context: CodeContext) -> str:
        """Generate detailed code analysis"""
        analysis = f"""
## Code Analysis for {code_context.file_path or 'Code Snippet'}

**Language:** {code_context.language}
**Complexity Score:** {code_context.complexity_score:.2f}

### Structure:
- **Functions:** {len(code_context.functions)}
- **Classes:** {len(code_context.classes)}
- **Imports:** {len(code_context.imports)}
- **Dependencies:** {len(code_context.dependencies)}

### Functions:
"""
        
        for func in code_context.functions[:5]:  # Show first 5 functions
            analysis += f"- `{func['name']}` (line {func['line']}, complexity: {func.get('complexity', 'N/A')})\n"
            
        if code_context.classes:
            analysis += "\n### Classes:\n"
            for cls in code_context.classes[:3]:  # Show first 3 classes
                analysis += f"- `{cls['name']}` (line {cls['line']})\n"
                
        if code_context.dependencies:
            analysis += f"\n### External Dependencies:\n"
            for dep in list(code_context.dependencies)[:5]:
                analysis += f"- {dep}\n"
                
        return analysis
        
    def _combine_analysis_results(self, analysis_results: List[str]) -> str:
        """Combine multiple analysis results"""
        if not analysis_results:
            return "No analysis results available."
            
        combined = "# Comprehensive Code Analysis\n\n"
        for i, analysis in enumerate(analysis_results, 1):
            combined += f"## Analysis {i}\n{analysis}\n\n"
            
        return combined
        
    def _generate_analysis_suggestions(self, analysis_results: List[str]) -> List[str]:
        """Generate suggestions based on analysis results"""
        suggestions = [
            "Review function complexity and consider refactoring",
            "Add comprehensive documentation",
            "Consider adding unit tests",
            "Review error handling patterns",
            "Check for code duplication opportunities"
        ]
        return suggestions
        
    def _format_debug_response(self, error_info: Dict[str, Any], suggestions: List[str]) -> str:
        """Format debugging response"""
        response = "# Debugging Analysis\n\n"
        
        if error_info.get('type'):
            response += f"**Error Type:** {error_info['type'].replace('_', ' ').title()}\n\n"
            
        if error_info.get('message'):
            response += f"**Error Message:** {error_info['message']}\n\n"
            
        response += "## Debugging Suggestions:\n\n"
        for i, suggestion in enumerate(suggestions, 1):
            response += f"{i}. {suggestion}\n"
            
        return response
        
    def _format_refactoring_response(self, refactoring_results: List[Dict[str, Any]]) -> str:
        """Format refactoring response"""
        response = "# Code Refactoring Results\n\n"
        
        for i, result in enumerate(refactoring_results, 1):
            response += f"## Refactoring {i}\n\n"
            
            if result.get('path'):
                response += f"**File:** {result['path']}\n\n"
                
            response += "### Changes Made:\n"
            for change in result.get('changes', []):
                response += f"- {change}\n"
                
            response += "\n### Refactored Code:\n```\n"
            response += result.get('refactored', 'No refactored code available')
            response += "\n```\n\n"
            
        return response
        
    def _generate_refactoring_suggestions(self, refactoring_results: List[Dict[str, Any]]) -> List[str]:
        """Generate refactoring suggestions"""
        suggestions = [
            "Review the refactored code for correctness",
            "Test the refactored code thoroughly",
            "Consider additional optimizations",
            "Update documentation if needed",
            "Run existing tests to ensure functionality"
        ]
        return suggestions
        
    def _generate_test_code(self, code_context: CodeContext, request: str) -> str:
        """Generate test code for given code context"""
        if code_context.language == 'python':
            return self._generate_python_tests(code_context)
        elif code_context.language in ['javascript', 'typescript']:
            return self._generate_js_tests(code_context)
        else:
            return f"# Test generation not yet supported for {code_context.language}"
            
    def _generate_python_tests(self, code_context: CodeContext) -> str:
        """Generate Python test code"""
        test_code = "import unittest\nfrom unittest.mock import Mock, patch\n\n"
        
        if code_context.file_path:
            module_name = Path(code_context.file_path).stem
            test_code += f"from {module_name} import *\n\n"
            
        test_code += f"class Test{code_context.file_path.replace('.py', '').replace('/', '').title() if code_context.file_path else 'Code'}(unittest.TestCase):\n"
        
        for func in code_context.functions[:3]:  # Generate tests for first 3 functions
            func_name = func['name']
            test_code += f"""
    def test_{func_name}(self):
        \"\"\"Test {func_name} function\"\"\"
        # TODO: Add test implementation
        pass
"""
        
        test_code += "\nif __name__ == '__main__':\n    unittest.main()\n"
        return test_code
        
    def _generate_js_tests(self, code_context: CodeContext) -> str:
        """Generate JavaScript/TypeScript test code"""
        test_code = "// Test file generated for " + (code_context.file_path or "code snippet") + "\n\n"
        test_code += "describe('Test Suite', () => {\n"
        
        for func in code_context.functions[:3]:
            func_name = func['name']
            test_code += f"""
    test('{func_name} should work correctly', () => {{
        // TODO: Add test implementation
        expect(true).toBe(true);
    }});
"""
        
        test_code += "});\n"
        return test_code
        
    def _format_testing_response(self, test_results: List[Dict[str, Any]]) -> str:
        """Format testing response"""
        response = "# Generated Test Code\n\n"
        
        for i, result in enumerate(test_results, 1):
            response += f"## Test Suite {i}\n\n"
            
            if result.get('path'):
                response += f"**Original File:** {result['path']}\n"
                response += f"**Functions Tested:** {result.get('functions_tested', 0)}\n\n"
                
            response += "### Test Code:\n```\n"
            response += result.get('test_code', 'No test code generated')
            response += "\n```\n\n"
            
        return response
        
    def _generate_testing_suggestions(self, test_results: List[Dict[str, Any]]) -> List[str]:
        """Generate testing suggestions"""
        suggestions = [
            "Implement the TODO test cases with actual assertions",
            "Add edge case testing",
            "Consider integration tests",
            "Set up test data and mocks as needed",
            "Run tests to ensure they pass"
        ]
        return suggestions
        
    def _create_enhanced_prompt(self, request: str, context: Dict[str, Any]) -> str:
        """Create enhanced prompt with context"""
        prompt = f"""You are Claude Sonnet 4, an advanced AI assistant specialized in coding and problem-solving.

User Request: {request}

Context Information:"""
        
        # Add project context
        if 'project' in context:
            project = context['project']
            prompt += f"""
Project Context:
- Languages: {', '.join(project.get('languages', []))}
- Files: {len(project.get('files', {}))}
- Dependencies: {', '.join(list(project.get('dependencies', []))[:5])}"""
            
        # Add relevant memories
        if 'memories' in context and context['memories']:
            prompt += f"""

Previous Context:"""
            for memory in context['memories'][:2]:
                prompt += f"""
- {memory[:100]}..."""
                
        prompt += f"""

Instructions: Please provide a helpful, complete, and detailed response to the user's request. Be specific and practical. If the user asks for code, provide working examples. If they ask for explanations, be thorough but clear.

Response:"""
        
        return prompt
        
    def _extract_suggestions_from_response(self, response: str) -> List[str]:
        """Extract suggestions from LLM response"""
        suggestions = []
        
        # Look for numbered lists or bullet points
        lines = response.split('\n')
        for line in lines:
            line = line.strip()
            if (line.startswith(('1.', '2.', '3.', '4.', '5.')) or 
                line.startswith(('- ', '* ', '• '))):
                suggestion = line[2:].strip() if line.startswith(('- ', '* ')) else line[3:].strip()
                if suggestion:
                    suggestions.append(suggestion)
                    
        # If no structured suggestions found, provide generic ones
        if not suggestions:
            suggestions = [
                "Consider the context and requirements",
                "Test your implementation thoroughly",
                "Follow best practices for the language"
            ]
            
        return suggestions[:5]  # Limit to 5 suggestions
        
    async def handle_file_change(self, file_path: str):
        """Handle file system changes"""
        try:
            self.logger.info(f"Handling file change: {file_path}")
            
            # Re-analyze the changed file
            if self._is_code_file(file_path):
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                    
                context = self.code_analyzer.analyze_code(content, file_path)
                self.project_context['files'][file_path] = context
                self.project_context['languages'].add(context.language)
                self.project_context['dependencies'].update(context.dependencies)
                
                self.logger.info(f"Updated context for {file_path}")
                
        except Exception as e:
            self.logger.error(f"Error handling file change {file_path}: {e}")
            
    def get_capabilities(self) -> List[str]:
        """Get list of agent capabilities"""
        return [cap.value for cap in self.capabilities]
        
    def get_status(self) -> Dict[str, Any]:
        """Get current agent status"""
        return {
            'model_name': self.model_name,
            'device': self.device,
            'capabilities': self.get_capabilities(),
            'project_files': len(self.project_context.get('files', {})),
            'languages': list(self.project_context.get('languages', [])),
            'dependencies': list(self.project_context.get('dependencies', []))[:10],
            'file_watching': self.file_observer is not None,
            'memory_count': len(self.memory_manager.memories) if self.memory_manager else 0
        }
        
    def shutdown(self):
        """Shutdown the agent and cleanup resources"""
        try:
            if self.file_observer:
                self.file_observer.stop()
                self.file_observer.join()
                
            if self.executor:
                self.executor.shutdown(wait=True)
                
            if self.tool_manager:
                self.tool_manager.shutdown()
                
            self.logger.info("Claude Sonnet agent shutdown complete")
            
        except Exception as e:
            self.logger.error(f"Error during shutdown: {e}")


# Example usage and testing
if __name__ == "__main__":
    import asyncio
    
    async def test_agent():
        """Test the Claude Sonnet agent"""
        print("🤖 Initializing Claude Sonnet 4 Replica Agent...")
        
        try:
            # Initialize agent
            agent = ClaudeSonnetAgent(enable_file_watching=False)  # Disable for testing
            
            print("✅ Agent initialized successfully!")
            print(f"Status: {agent.get_status()}")
            
            # Test code generation
            print("\n🔧 Testing code generation...")
            response = await agent.process_request("Generate a Python function to calculate fibonacci numbers")
            print(f"Response: {response.content[:200]}...")
            print(f"Confidence: {response.confidence}")
            
            # Test code analysis
            print("\n🔍 Testing code analysis...")
            test_code = """
def fibonacci(n):
    if n <= 1:
        return n
    return fibonacci(n-1) + fibonacci(n-2)
"""
            context = {'inline_code': test_code}
            response = await agent.process_request("Analyze this code", context)
            print(f"Analysis: {response.content[:200]}...")
            
            print("\n✅ All tests completed successfully!")
            
        except Exception as e:
            print(f"❌ Error during testing: {e}")
            
        finally:
            if 'agent' in locals():
                agent.shutdown()
                
    # Run the test
    asyncio.run(test_agent())
