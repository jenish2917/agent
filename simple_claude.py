#!/usr/bin/env python3
"""
Simple Claude Sonnet 4 Replica Launcher
"""

import sys
import os
from pathlib import Path

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

print("🤖 Starting Claude Sonnet 4 Replica...")
print("   Powered by GLM 4.5 - No paid APIs required!")
print("   This may take a moment on first run...")
print()

try:
    from claude_sonnet_agent import ClaudeSonnetAgent
    import asyncio
    
    async def main():
        # Initialize agent
        agent = ClaudeSonnetAgent(enable_file_watching=False)  # Disable file watching for simplicity
        
        print("✅ Claude Sonnet 4 Replica ready!")
        print("📋 Type 'help' for commands, 'exit' to quit")
        print()
        
        while True:
            try:
                # Get user input
                user_input = input("🧑 You: ").strip()
                
                if not user_input:
                    continue
                    
                if user_input.lower() in ['exit', 'quit', 'bye']:
                    print("👋 Goodbye!")
                    break
                elif user_input.lower() == 'help':
                    print("""
🆘 Claude Sonnet 4 Replica Help:

🎯 What I can do:
• Generate code in any programming language
• Analyze and review your code
• Debug errors and fix issues
• Refactor code for better quality
• Generate tests and documentation
• Answer programming questions
• Design system architecture

💡 Example requests:
• "Generate a Python function to sort a list"
• "Explain this JavaScript code: [paste code]"
• "Fix this error: TypeError in line 5"
• "Refactor this function to be more efficient"
• "Create unit tests for this class"

🚀 Commands:
• help - Show this help
• exit/quit - Exit the program
                    """)
                    continue
                    
                # Process with agent
                print("🤖 Claude Sonnet is thinking...")
                
                try:
                    response = await agent.process_request(user_input)
                    
                    print(f"\n🤖 Claude Sonnet (Confidence: {response.confidence:.1%}):")
                    
                    # Handle different response types
                    if response.content and len(response.content.strip()) > 2:
                        print(response.content)
                    else:
                        # Fallback response for incomplete generations
                        print(f"I understand you want me to help with: '{user_input}'")
                        print("\nHere are some ways I can assist:")
                        print("• Generate code in any programming language")
                        print("• Analyze and debug existing code") 
                        print("• Explain programming concepts")
                        print("• Help with project architecture")
                        print("• Create documentation and tests")
                        print("\nCould you please be more specific about what you'd like me to do?")
                    
                    if response.suggestions:
                        print("\n💡 Suggestions:")
                        for i, suggestion in enumerate(response.suggestions, 1):
                            print(f"   {i}. {suggestion}")
                            
                except Exception as e:
                    print(f"❌ Error processing request: {e}")
                    print("💡 Try rephrasing your request or being more specific.")
                        
                print()
                
            except KeyboardInterrupt:
                print("\n👋 Goodbye!")
                break
            except Exception as e:
                print(f"❌ Error: {e}")
                
        # Cleanup
        agent.shutdown()
        
    # Run the main loop
    asyncio.run(main())
    
except ImportError as e:
    print(f"❌ Missing dependencies: {e}")
    print("💡 Please run: pip install -r requirements.txt")
except Exception as e:
    print(f"❌ Error starting agent: {e}")
    print("💡 Check the logs for more details")
