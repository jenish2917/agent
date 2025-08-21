#!/usr/bin/env python3
"""
CodePilot Agent - An AI coding assistant powered by GLM 4.5 from Hugging Face with LangChain
Based on the prompt configurations in the copilot In directory
"""

import os
import json
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from pathlib import Path

# LangChain imports
from langchain_huggingface import HuggingFacePipeline
from langchain.schema import BaseMessage, HumanMessage, SystemMessage, AIMessage
from langchain.memory import ConversationBufferMemory
from langchain.callbacks.base import BaseCallbackHandler
from langchain.chains import ConversationChain
from langchain.prompts import PromptTemplate

# Transformers for GLM 4.5
from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
import torch

# For tool handling
import inspect
import asyncio
from dataclasses import dataclass
from enum import Enum


class AgentMode(Enum):
    """Different modes of operation for CodePilot"""
    CLI = "cli"
    CHAT = "chat"
    AGENT_V1_0 = "agent_v1_0"
    AGENT_V1_2 = "agent_v1_2"
    MEMORY = "memory"


@dataclass
class ToolCall:
    """Represents a tool call with its parameters"""
    name: str
    parameters: Dict[str, Any]
    explanation: Optional[str] = None


class CodePilotCallback(BaseCallbackHandler):
    """Custom callback handler for CodePilot agent"""
    
    def __init__(self):
        self.logs = []
        
    def on_llm_start(self, serialized: Dict[str, Any], prompts: List[str], **kwargs: Any) -> None:
        self.logs.append(f"[{datetime.now()}] LLM started with prompt length: {len(prompts[0]) if prompts else 0}")
        
    def on_llm_end(self, response, **kwargs: Any) -> None:
        self.logs.append(f"[{datetime.now()}] LLM completed")
        
    def on_llm_error(self, error: Exception, **kwargs: Any) -> None:
        self.logs.append(f"[{datetime.now()}] LLM error: {error}")


class CodePilotAgent:
    """
    CodePilot - An AI coding assistant powered by GLM 4.5 from Hugging Face with LangChain
    
    This agent integrates multiple prompt configurations and supports different operating modes
    based on the prompt files in the copilot In directory.
    """
    
    def __init__(self, 
                 model_name: str = "THUDM/glm-4-9b-chat",
                 mode: AgentMode = AgentMode.CLI,
                 device: str = "auto",
                 max_length: int = 4096,
                 temperature: float = 0.7):
        """
        Initialize the CodePilot agent
        
        Args:
            model_name: Hugging Face model identifier for GLM 4.5
            mode: Operating mode (CLI, CHAT, etc.)
            device: Device to run the model on
            max_length: Maximum sequence length
            temperature: Sampling temperature
        """
        self.model_name = model_name
        self.mode = mode
        self.device = device
        self.max_length = max_length
        self.temperature = temperature
        
        # Initialize logging
        self.setup_logging()
        
        # Load prompts from files
        self.prompts = self.load_prompts()
        
        # Initialize model and chain
        self.tokenizer = None
        self.model = None
        self.llm = None
        self.memory = None
        self.chain = None
        self.callback = CodePilotCallback()
        
        # Tool registry
        self.tools = {}
        self.available_tools = []
        
        # Initialize the agent
        self.initialize_agent()
        
    def setup_logging(self):
        """Setup logging configuration"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('codepilot_agent.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
    def load_prompts(self) -> Dict[str, str]:
        """Load all prompt configurations from the copilot In directory"""
        prompts = {}
        prompt_dir = Path("e:/Agent/copilot In")
        
        if not prompt_dir.exists():
            self.logger.warning(f"Prompt directory not found: {prompt_dir}")
            return prompts
            
        prompt_files = [
            "Agent CLI Prompt 2025-08-07.txt",
            "Agent Prompt v1.0.txt", 
            "Agent Prompt v1.2.txt",
            "Agent Prompt.txt",
            "Chat Prompt.txt",
            "Memory Prompt.txt",
            "Memory Rating Prompt.txt"
        ]
        
        for filename in prompt_files:
            file_path = prompt_dir / filename
            if file_path.exists():
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        prompts[filename] = f.read()
                    self.logger.info(f"Loaded prompt: {filename}")
                except Exception as e:
                    self.logger.error(f"Error loading {filename}: {e}")
            else:
                self.logger.warning(f"Prompt file not found: {filename}")
                
        # Load tools configuration
        tools_file = prompt_dir / "Agent Tools v1.0.json"
        if tools_file.exists():
            try:
                with open(tools_file, 'r', encoding='utf-8') as f:
                    tools_data = json.load(f)
                    prompts["tools_config"] = tools_data
                self.logger.info("Loaded tools configuration")
            except Exception as e:
                self.logger.error(f"Error loading tools config: {e}")
                
        return prompts
        
    def initialize_agent(self):
        """Initialize the GLM 4.5 model and LangChain components"""
        try:
            self.logger.info(f"Initializing CodePilot agent with {self.model_name}")
            
            # Initialize tokenizer and model
            self.tokenizer = AutoTokenizer.from_pretrained(
                self.model_name,
                trust_remote_code=True
            )
            
            # Set device
            if self.device == "auto":
                self.device = "cuda" if torch.cuda.is_available() else "cpu"
                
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
                temperature=self.temperature,
                do_sample=True,
                pad_token_id=self.tokenizer.eos_token_id
            )
            
            # Initialize LangChain LLM
            self.llm = HuggingFacePipeline(pipeline=pipe)
            
            # Initialize memory
            self.memory = ConversationBufferMemory(return_messages=True)
            
            # Setup conversation chain with appropriate prompt
            system_prompt = self.get_system_prompt()
            prompt_template = PromptTemplate(
                input_variables=["history", "input"],
                template=system_prompt + "\n\nConversation History:\n{history}\n\nUser: {input}\nCodePilot:"
            )
            
            self.chain = ConversationChain(
                llm=self.llm,
                memory=self.memory,
                prompt=prompt_template,
                callbacks=[self.callback],
                verbose=True
            )
            
            # Initialize tools
            self.initialize_tools()
            
            self.logger.info("CodePilot agent initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize agent: {e}")
            raise
            
    def get_system_prompt(self) -> str:
        """Get the appropriate system prompt based on the current mode"""
        prompt_mapping = {
            AgentMode.CLI: "Agent CLI Prompt 2025-08-07.txt",
            AgentMode.CHAT: "Chat Prompt.txt",
            AgentMode.AGENT_V1_0: "Agent Prompt v1.0.txt",
            AgentMode.AGENT_V1_2: "Agent Prompt v1.2.txt",
            AgentMode.MEMORY: "Memory Prompt.txt"
        }
        
        prompt_file = prompt_mapping.get(self.mode, "Agent CLI Prompt 2025-08-07.txt")
        return self.prompts.get(prompt_file, "You are CodePilot, an AI coding assistant.")
        
    def initialize_tools(self):
        """Initialize available tools based on the tools configuration"""
        if "tools_config" not in self.prompts:
            self.logger.warning("No tools configuration found")
            return
            
        tools_config = self.prompts["tools_config"]
        
        # Register basic tools
        self.register_tool("codebase_search", self.codebase_search)
        self.register_tool("read_file", self.read_file)
        self.register_tool("edit_file", self.edit_file)
        self.register_tool("list_dir", self.list_dir)
        self.register_tool("grep_search", self.grep_search)
        self.register_tool("run_terminal_cmd", self.run_terminal_cmd)
        
        self.logger.info(f"Initialized {len(self.tools)} tools")
        
    def register_tool(self, name: str, func: callable):
        """Register a tool function"""
        self.tools[name] = func
        self.available_tools.append({
            "name": name,
            "function": func,
            "signature": inspect.signature(func)
        })
        
    # Tool implementations
    def codebase_search(self, query: str, target_directories: List[str] = None) -> str:
        """Semantic search tool for finding relevant code"""
        self.logger.info(f"Codebase search: {query}")
        # Implementation would integrate with actual semantic search
        return f"Search results for: {query}"
        
    def read_file(self, file_path: str, start_line: int = 1, end_line: int = None) -> str:
        """Read file contents"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                if end_line is None:
                    end_line = len(lines)
                selected_lines = lines[start_line-1:end_line]
                return ''.join(selected_lines)
        except Exception as e:
            return f"Error reading file: {e}"
            
    def edit_file(self, file_path: str, content: str, instructions: str = "") -> str:
        """Edit a file with given content"""
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            return f"File {file_path} edited successfully"
        except Exception as e:
            return f"Error editing file: {e}"
            
    def list_dir(self, path: str = ".") -> str:
        """List directory contents"""
        try:
            items = os.listdir(path)
            return "\n".join(items)
        except Exception as e:
            return f"Error listing directory: {e}"
            
    def grep_search(self, pattern: str, file_pattern: str = "*") -> str:
        """Search for patterns in files"""
        # Implementation would use actual grep or equivalent
        return f"Grep search for pattern: {pattern}"
        
    def run_terminal_cmd(self, command: str, background: bool = False) -> str:
        """Execute terminal command"""
        self.logger.info(f"Running command: {command}")
        # Implementation would execute actual commands safely
        return f"Command executed: {command}"
        
    def process_input(self, user_input: str) -> str:
        """Process user input and generate response"""
        try:
            self.logger.info(f"Processing input: {user_input[:100]}...")
            
            # Check for tool calls in the input
            tool_calls = self.extract_tool_calls(user_input)
            
            if tool_calls:
                # Execute tools and include results in context
                tool_results = []
                for tool_call in tool_calls:
                    result = self.execute_tool(tool_call)
                    tool_results.append(f"Tool {tool_call.name}: {result}")
                
                # Add tool results to the context
                enhanced_input = f"{user_input}\n\nTool Results:\n" + "\n".join(tool_results)
            else:
                enhanced_input = user_input
                
            # Generate response using the conversation chain
            response = self.chain.run(enhanced_input)
            
            self.logger.info("Response generated successfully")
            return response
            
        except Exception as e:
            self.logger.error(f"Error processing input: {e}")
            return f"I encountered an error: {e}. Please try again."
            
    def extract_tool_calls(self, text: str) -> List[ToolCall]:
        """Extract tool calls from the input text"""
        # This would implement actual tool call parsing
        # For now, return empty list
        return []
        
    def execute_tool(self, tool_call: ToolCall) -> str:
        """Execute a tool call"""
        if tool_call.name not in self.tools:
            return f"Tool {tool_call.name} not found"
            
        try:
            func = self.tools[tool_call.name]
            result = func(**tool_call.parameters)
            return str(result)
        except Exception as e:
            return f"Error executing tool {tool_call.name}: {e}"
            
    def set_mode(self, mode: AgentMode):
        """Change the operating mode of the agent"""
        self.mode = mode
        self.logger.info(f"Switched to mode: {mode.value}")
        
        # Update the conversation chain with new prompt
        system_prompt = self.get_system_prompt()
        prompt_template = PromptTemplate(
            input_variables=["history", "input"],
            template=system_prompt + "\n\nConversation History:\n{history}\n\nUser: {input}\nCodePilot:"
        )
        self.chain.prompt = prompt_template
        
    def get_status(self) -> Dict[str, Any]:
        """Get current status of the agent"""
        return {
            "model_name": self.model_name,
            "mode": self.mode.value,
            "device": self.device,
            "available_tools": [tool["name"] for tool in self.available_tools],
            "memory_size": len(self.memory.buffer) if self.memory else 0,
            "logs_count": len(self.callback.logs)
        }
        
    def save_session(self, filename: str):
        """Save current session to file"""
        session_data = {
            "mode": self.mode.value,
            "memory": self.memory.buffer if self.memory else [],
            "logs": self.callback.logs,
            "timestamp": datetime.now().isoformat()
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(session_data, f, indent=2, default=str)
            
        self.logger.info(f"Session saved to {filename}")
        
    def load_session(self, filename: str):
        """Load session from file"""
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                session_data = json.load(f)
                
            # Restore mode
            self.mode = AgentMode(session_data.get("mode", "cli"))
            
            # Restore memory
            if "memory" in session_data and self.memory:
                self.memory.buffer = session_data["memory"]
                
            self.logger.info(f"Session loaded from {filename}")
            
        except Exception as e:
            self.logger.error(f"Error loading session: {e}")


def main():
    """Main entry point for CodePilot agent"""
    print("🤖 CodePilot Agent - GLM 4.5 with LangChain")
    print("=" * 50)
    
    try:
        # Initialize agent
        agent = CodePilotAgent(mode=AgentMode.CLI)
        
        print(f"✅ Agent initialized successfully!")
        print(f"Mode: {agent.mode.value}")
        print(f"Model: {agent.model_name}")
        print(f"Device: {agent.device}")
        print(f"Available tools: {len(agent.tools)}")
        print("\nType 'help' for commands, 'quit' to exit")
        print("-" * 50)
        
        # Interactive loop
        while True:
            try:
                user_input = input("\n👤 You: ").strip()
                
                if user_input.lower() in ['quit', 'exit', 'bye']:
                    print("👋 Goodbye!")
                    break
                    
                elif user_input.lower() == 'help':
                    print("""
Available commands:
- help: Show this help message
- status: Show agent status
- mode <mode>: Change mode (cli, chat, agent_v1_0, agent_v1_2, memory)
- tools: List available tools
- save <filename>: Save current session
- load <filename>: Load session
- quit/exit: Exit the agent
                    """)
                    continue
                    
                elif user_input.lower() == 'status':
                    status = agent.get_status()
                    for key, value in status.items():
                        print(f"  {key}: {value}")
                    continue
                    
                elif user_input.lower() == 'tools':
                    print("Available tools:")
                    for tool in agent.available_tools:
                        print(f"  - {tool['name']}")
                    continue
                    
                elif user_input.lower().startswith('mode '):
                    mode_name = user_input[5:].strip()
                    try:
                        new_mode = AgentMode(mode_name)
                        agent.set_mode(new_mode)
                        print(f"✅ Switched to {new_mode.value} mode")
                    except ValueError:
                        print(f"❌ Invalid mode. Available: {[m.value for m in AgentMode]}")
                    continue
                    
                elif user_input.lower().startswith('save '):
                    filename = user_input[5:].strip()
                    agent.save_session(filename)
                    print(f"✅ Session saved to {filename}")
                    continue
                    
                elif user_input.lower().startswith('load '):
                    filename = user_input[5:].strip()
                    agent.load_session(filename)
                    print(f"✅ Session loaded from {filename}")
                    continue
                
                if not user_input:
                    continue
                    
                # Process the input
                print("\n🤖 CodePilot: ", end="")
                response = agent.process_input(user_input)
                print(response)
                
            except KeyboardInterrupt:
                print("\n👋 Goodbye!")
                break
            except Exception as e:
                print(f"\n❌ Error: {e}")
                
    except Exception as e:
        print(f"❌ Failed to initialize agent: {e}")
        return 1
        
    return 0


if __name__ == "__main__":
    exit(main())
