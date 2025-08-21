#!/usr/bin/env python3
"""
Claude Sonnet 4 Replica Launcher
Launch the enhanced CodePilot with Claude Sonnet 4 capabilities using GLM 4.5
"""

import asyncio
import sys
import os
import argparse
import logging
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.table import Table
import configparser

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

from claude_sonnet_agent import ClaudeSonnetAgent, AgentCapability


class ClaudeSonnetLauncher:
    """Launch and manage Claude Sonnet 4 replica"""
    
    def __init__(self):
        self.console = Console()
        self.agent = None
        self.cli = None
        
    def display_banner(self):
        """Display startup banner"""
        banner_text = Text()
        banner_text.append("🤖 Claude Sonnet 4 Replica", style="bold blue")
        banner_text.append("\n")
        banner_text.append("Powered by GLM 4.5 + Advanced AI Capabilities", style="italic cyan")
        
        feature_text = Text()
        feature_text.append("✨ Features:\n", style="bold yellow")
        feature_text.append("• Advanced Code Generation & Analysis\n", style="green")
        feature_text.append("• Real-time Code Collaboration\n", style="green")
        feature_text.append("• Intelligent Debugging & Refactoring\n", style="green")
        feature_text.append("• Multi-language Support\n", style="green")
        feature_text.append("• Context-aware Responses\n", style="green")
        feature_text.append("• GitHub Copilot-like Suggestions\n", style="green")
        feature_text.append("• Security & Performance Analysis\n", style="green")
        
        self.console.print(Panel(banner_text, title="🚀 CodePilot Enhanced", border_style="blue"))
        self.console.print(Panel(feature_text, title="🎯 Capabilities", border_style="green"))
        
    def check_system_requirements(self):
        """Check if system meets requirements"""
        self.console.print("🔍 Checking system requirements...", style="yellow")
        
        # Check Python version
        if sys.version_info < (3, 8):
            self.console.print("❌ Python 3.8+ required", style="red")
            return False
            
        # Check available memory
        try:
            import psutil
            memory_gb = psutil.virtual_memory().total / (1024**3)
            if memory_gb < 4:
                self.console.print(f"⚠️  Low memory detected: {memory_gb:.1f}GB (4GB+ recommended)", style="yellow")
            else:
                self.console.print(f"✅ Memory: {memory_gb:.1f}GB", style="green")
        except ImportError:
            self.console.print("⚠️  Could not check memory (install psutil for better diagnostics)", style="yellow")
            
        # Check GPU availability
        try:
            import torch
            if torch.cuda.is_available():
                gpu_name = torch.cuda.get_device_name(0)
                self.console.print(f"✅ GPU detected: {gpu_name}", style="green")
            else:
                self.console.print("ℹ️  No GPU detected - will use CPU (slower)", style="cyan")
        except ImportError:
            self.console.print("⚠️  PyTorch not installed", style="yellow")
            
        self.console.print("✅ System check complete\n", style="green")
        return True
        
    async def initialize_agent(self, config_path="config.ini"):
        """Initialize the Claude Sonnet agent"""
        self.console.print("🤖 Initializing Claude Sonnet 4 Replica Agent...", style="blue")
        
        try:
            # Load configuration
            config = configparser.ConfigParser()
            if os.path.exists(config_path):
                config.read(config_path)
            else:
                # Create default config
                self.create_default_config(config_path)
                config.read(config_path)
                
            # Get model settings
            model_name = config.get('model', 'model_name', fallback='THUDM/glm-4-9b-chat')
            device = config.get('model', 'device', fallback='auto')
            max_length = config.getint('model', 'max_length', fallback=8192)
            temperature = config.getfloat('model', 'temperature', fallback=0.7)
            
            # Initialize agent
            self.agent = ClaudeSonnetAgent(
                model_name=model_name,
                device=device,
                max_length=max_length,
                temperature=temperature,
                enable_file_watching=True
            )
            
            # Display agent status
            status = self.agent.get_status()
            self.display_agent_status(status)
            
            self.console.print("✅ Claude Sonnet agent initialized successfully!\n", style="green")
            return True
            
        except Exception as e:
            self.console.print(f"❌ Failed to initialize agent: {e}", style="red")
            return False
            
    def create_default_config(self, config_path):
        """Create default configuration file"""
        config = configparser.ConfigParser()
        
        config['model'] = {
            'model_name': 'THUDM/glm-4-9b-chat',
            'device': 'auto',
            'max_length': '8192',
            'temperature': '0.7'
        }
        
        config['agent'] = {
            'enable_file_watching': 'true',
            'enable_memory': 'true',
            'enable_tools': 'true',
            'default_mode': 'assistant'
        }
        
        config['logging'] = {
            'level': 'INFO',
            'file': 'claude_sonnet_agent.log'
        }
        
        config['security'] = {
            'safe_mode': 'true',
            'validate_inputs': 'true'
        }
        
        with open(config_path, 'w') as f:
            config.write(f)
            
        self.console.print(f"📝 Created default config: {config_path}", style="cyan")
        
    def display_agent_status(self, status):
        """Display agent status information"""
        table = Table(title="🤖 Agent Status", show_header=True, header_style="bold blue")
        table.add_column("Property", style="cyan")
        table.add_column("Value", style="green")
        
        table.add_row("Model", status['model_name'])
        table.add_row("Device", status['device'])
        table.add_row("Project Files", str(status['project_files']))
        table.add_row("Languages", ', '.join(status['languages']) or 'None detected')
        table.add_row("Dependencies", ', '.join(status['dependencies'][:5]) or 'None')
        table.add_row("File Watching", "✅ Enabled" if status['file_watching'] else "❌ Disabled")
        table.add_row("Memory Count", str(status['memory_count']))
        table.add_row("Capabilities", str(len(status['capabilities'])))
        
        self.console.print(table)
        
    async def run_interactive_mode(self):
        """Run interactive CLI mode"""
        self.console.print("🎯 Starting Interactive Mode...\n", style="blue")
        
        # Welcome message
        welcome_msg = """
Welcome to Claude Sonnet 4 Replica! 🤖

I'm your advanced AI coding assistant with the following capabilities:
• Advanced code generation and analysis
• Real-time debugging and refactoring  
• Multi-language support (Python, JS, TS, Java, C++, etc.)
• Context-aware intelligent responses
• GitHub Copilot-like suggestions
• Security and performance analysis

Type 'help' for available commands or just start asking questions!
Examples:
- "Generate a Python class for user authentication"
- "Analyze this code for potential issues"
- "Help me debug this error: NameError..."
- "Refactor this function to be more efficient"
"""
        
        self.console.print(Panel(welcome_msg, title="🎯 Ready to Code!", border_style="green"))
        
        # Main interaction loop
        while True:
            try:
                # Get user input
                user_input = self.console.input("\n[bold cyan]You:[/bold cyan] ").strip()
                
                if not user_input:
                    continue
                    
                # Handle special commands
                if user_input.lower() in ['exit', 'quit', 'bye']:
                    self.console.print("👋 Goodbye! Thanks for using Claude Sonnet 4 Replica!", style="blue")
                    break
                elif user_input.lower() == 'help':
                    self.show_help()
                    continue
                elif user_input.lower() == 'status':
                    status = self.agent.get_status()
                    self.display_agent_status(status)
                    continue
                elif user_input.lower() == 'capabilities':
                    self.show_capabilities()
                    continue
                elif user_input.lower() == 'clear':
                    os.system('cls' if os.name == 'nt' else 'clear')
                    continue
                    
                # Process with agent
                self.console.print("🤖 [italic]Claude Sonnet is thinking...[/italic]", style="yellow")
                
                response = await self.agent.process_request(user_input)
                
                # Display response
                self.display_agent_response(response)
                
            except KeyboardInterrupt:
                self.console.print("\n👋 Goodbye! Thanks for using Claude Sonnet 4 Replica!", style="blue")
                break
            except Exception as e:
                self.console.print(f"❌ Error: {e}", style="red")
                
    def show_help(self):
        """Show help information"""
        help_text = """
🆘 Claude Sonnet 4 Replica - Help

🎯 Basic Commands:
• help       - Show this help message
• status     - Show agent status
• capabilities - Show available capabilities  
• clear      - Clear screen
• exit/quit  - Exit the program

🤖 AI Capabilities:
• Code Generation: "Generate a Python function for..."
• Code Analysis: "Analyze this code for issues..."
• Debugging: "Help me fix this error..."
• Refactoring: "Improve this code structure..."
• Testing: "Generate tests for this function..."
• Documentation: "Add documentation to this code..."

💡 Tips:
• Be specific in your requests for better results
• Mention the programming language when relevant
• Provide code snippets for analysis/debugging
• Ask follow-up questions for clarification

🎯 Example Requests:
• "Create a REST API endpoint in Python Flask"
• "Explain what this JavaScript function does"
• "Fix the syntax error in this code: [paste code]"
• "Optimize this algorithm for better performance"
• "Generate unit tests for this class"
"""
        
        self.console.print(Panel(help_text, title="🆘 Help", border_style="blue"))
        
    def show_capabilities(self):
        """Show agent capabilities"""
        capabilities = self.agent.get_capabilities()
        
        table = Table(title="🎯 Claude Sonnet 4 Replica Capabilities", show_header=True)
        table.add_column("Capability", style="cyan")
        table.add_column("Description", style="green")
        
        capability_descriptions = {
            'code_generation': 'Generate code from natural language descriptions',
            'code_analysis': 'Analyze code structure, complexity, and quality',
            'code_refactoring': 'Improve and restructure existing code',
            'debugging': 'Help identify and fix errors and bugs',
            'testing': 'Generate unit tests and test strategies',
            'documentation': 'Create comprehensive code documentation',
            'architecture_design': 'Design system architecture and patterns',
            'performance_optimization': 'Optimize code for better performance',
            'security_analysis': 'Identify security vulnerabilities',
            'api_integration': 'Help with API design and integration',
            'database_design': 'Design database schemas and queries',
            'deployment': 'Assist with deployment strategies',
            'real_time_collaboration': 'Real-time code monitoring and suggestions',
            'context_awareness': 'Understand project context and history',
            'multi_language_support': 'Support for multiple programming languages'
        }
        
        for cap in capabilities:
            description = capability_descriptions.get(cap, 'Advanced AI capability')
            table.add_row(cap.replace('_', ' ').title(), description)
            
        self.console.print(table)
        
    def display_agent_response(self, response):
        """Display agent response with formatting"""
        # Response header
        confidence_color = "green" if response.confidence > 0.7 else "yellow" if response.confidence > 0.4 else "red"
        confidence_text = f"Confidence: {response.confidence:.1%}"
        
        header = Text()
        header.append("🤖 Claude Sonnet: ", style="bold blue")
        header.append(f"({confidence_text})", style=confidence_color)
        
        self.console.print(header)
        
        # Main content
        if response.response_type.value == "code":
            self.console.print(Panel(response.content, title="📝 Generated Code", border_style="green"))
        elif response.response_type.value == "diff":
            self.console.print(Panel(response.content, title="🔄 Code Changes", border_style="yellow"))
        else:
            self.console.print(response.content)
            
        # Reasoning
        if response.reasoning:
            self.console.print(f"\n💭 [italic]Reasoning: {response.reasoning}[/italic]", style="cyan")
            
        # Suggestions
        if response.suggestions:
            self.console.print("\n💡 [bold]Suggestions:[/bold]", style="yellow")
            for i, suggestion in enumerate(response.suggestions, 1):
                self.console.print(f"   {i}. {suggestion}", style="yellow")
                
        # Metadata
        if response.metadata:
            self.console.print(f"\n📊 [italic]Additional info: {response.metadata}[/italic]", style="dim")
            
    async def shutdown(self):
        """Shutdown the launcher"""
        if self.agent:
            self.agent.shutdown()


async def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Claude Sonnet 4 Replica - Advanced AI Coding Assistant",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument(
        "--config", "-c",
        default="config.ini",
        help="Configuration file path"
    )
    
    parser.add_argument(
        "--test",
        action="store_true",
        help="Run test mode instead of interactive"
    )
    
    parser.add_argument(
        "--no-banner",
        action="store_true",
        help="Skip startup banner"
    )
    
    args = parser.parse_args()
    
    launcher = ClaudeSonnetLauncher()
    
    try:
        # Display banner
        if not args.no_banner:
            launcher.display_banner()
            
        # Check system requirements
        if not launcher.check_system_requirements():
            return 1
            
        # Initialize agent
        if not await launcher.initialize_agent(args.config):
            return 1
            
        # Run test or interactive mode
        if args.test:
            await run_test_mode(launcher.agent)
        else:
            await launcher.run_interactive_mode()
            
    except KeyboardInterrupt:
        launcher.console.print("\n👋 Interrupted by user", style="yellow")
    except Exception as e:
        launcher.console.print(f"❌ Fatal error: {e}", style="red")
        return 1
    finally:
        await launcher.shutdown()
        
    return 0


async def run_test_mode(agent):
    """Run agent in test mode"""
    console = Console()
    console.print("🧪 Running test mode...\n", style="blue")
    
    test_requests = [
        "Generate a Python function to calculate prime numbers",
        "Explain the differences between lists and tuples in Python",
        "Create a simple REST API endpoint using Flask",
        "Show me how to implement error handling in JavaScript"
    ]
    
    for i, request in enumerate(test_requests, 1):
        console.print(f"Test {i}: {request}", style="cyan")
        
        try:
            response = await agent.process_request(request)
            console.print(f"✅ Response generated (confidence: {response.confidence:.1%})", style="green")
            console.print(f"   Content length: {len(response.content)} chars")
            console.print(f"   Suggestions: {len(response.suggestions)}")
        except Exception as e:
            console.print(f"❌ Test failed: {e}", style="red")
            
        console.print()
        
    console.print("🧪 Test mode completed!", style="blue")


if __name__ == "__main__":
    asyncio.run(main())
