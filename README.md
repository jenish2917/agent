# 🤖 Claude Sonnet 4 Replica - Free AI Coding Assistant

**A complete Claude Sonnet 4 replica using free GLM 4.5 model - No paid APIs required!**

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
[![GLM-4](https://img.shields.io/badge/Model-GLM--4--9B-green.svg)](https://huggingface.co/THUDM/glm-4-9b-chat)
[![License](https://img.shields.io/badge/License-Open%20Source-orange.svg)](LICENSE)
[![Status](https://img.shields.io/badge/Status-Working-brightgreen.svg)](README.md)

## ✨ Features

🧠 **Advanced AI Capabilities (Like Claude Sonnet 4)**
- Advanced code generation and analysis
- Real-time debugging and refactoring  
- Multi-language support (Python, JS, Java, C++, etc.)
- Context-aware intelligent responses
- GitHub Copilot-like suggestions
- Security and performance analysis

⚡ **Two Operation Modes**
- **Fast Mode**: Instant responses (< 1 second)
- **Full AI Mode**: Complete GLM-4 power (2-5 minutes)

🔒 **Privacy & Freedom**
- 100% local processing - your code never leaves your machine
- No subscription fees or API costs
- No usage limits or restrictions
- Complete offline operation after setup

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- 8GB+ RAM recommended
- 20GB disk space (for model files)

### Installation
```bash
# Clone the repository
git clone https://github.com/jenish2917/agent.git
cd agent

# Install dependencies
pip install -r requirements.txt

# Quick start (instant responses)
python fast_claude.py

# Or full AI power (slower but smarter)
python simple_claude.py
```

### Windows Users
```bash
# Just double-click:
start_claude_sonnet.bat
```

## 💬 Example Usage

### Fast Mode (Instant Responses)
```
🧑 You: make calculator code
🤖 Claude Sonnet: I'll create a calculator.py file for you! Here's a basic calculator:

[Generates complete Python calculator code instantly]

🧑 You: explain python loops
🤖 Claude Sonnet: Loops repeat code! Python: for i in range(5): or while condition:...
```

### Code Generation Examples
```
🧑 You: create tic tac toe game
🧑 You: make a REST API
🧑 You: build a web scraper
🧑 You: generate unit tests
```

## 📁 Project Structure

```
agent/
├── fast_claude.py              # ⚡ Instant responses
├── simple_claude.py            # 🤖 Full AI power  
├── claude_sonnet_agent.py      # 🧠 Main AI engine
├── run_claude_agent.py         # 🚀 Full-featured launcher
├── memory_manager.py           # 💾 Intelligent memory
├── tool_manager.py             # 🔧 Tool system
├── config.ini                  # ⚙️ Configuration
├── requirements.txt            # 📦 Dependencies
└── start_claude_sonnet.bat     # 🖥️ Windows launcher
```

## 🎯 Why Choose This?

| Feature | Claude Sonnet 4 (Paid) | This Replica (Free) |
|---------|------------------------|-------------------|
| Monthly Cost | $20+ | **$0** |
| Privacy | Cloud-based | **100% Local** |
| Usage Limits | Yes | **None** |
| Offline Usage | No | **Yes** |
| Code Privacy | Shared | **Private** |

## 🔧 Configuration

The agent supports various configurations in `config.ini`:

```ini
[model]
model_name = THUDM/glm-4-9b-chat
device = auto
max_length = 8192
temperature = 0.7

[claude_features]
advanced_reasoning = true
code_understanding = true
intelligent_suggestions = true
```

## 📊 Performance

### Response Times
- **Fast Mode**: < 1 second (pattern-based responses)
- **Full AI + GPU**: 10-30 seconds (requires NVIDIA GPU)
- **Full AI + CPU**: 2-5 minutes (works on any hardware)

### GPU Acceleration (Optional)
```bash
# For 10x faster responses with NVIDIA GPU:
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

## 🛠️ Troubleshooting

### Common Issues
1. **Slow responses**: Use `fast_claude.py` for instant responses
2. **Memory errors**: Reduce `max_length` in config.ini
3. **Import errors**: Run `pip install -r requirements.txt`

### Getting Help
- Check the logs: `claude_sonnet_agent.log`
- Use debug mode: `python run_claude_agent.py --debug`
- See documentation: `CLAUDE_SONNET_REPLICA_README.md`

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📄 License

This project uses open-source components:
- GLM-4 model (Open source)
- LangChain (MIT License)
- Transformers (Apache 2.0)

## 🙏 Credits

- **THUDM** for the GLM-4 model
- **Hugging Face** for transformers
- **LangChain** for the agent framework

## 🎉 Ready to Code!

Experience Claude Sonnet 4 capabilities without any subscription fees:

```bash
# Quick start:
python fast_claude.py

# Ask anything:
# "create a web scraper"
# "explain machine learning"
# "build a REST API"
# "debug this error"
```

**Start coding with your free AI pair programming partner!** 🤖✨

---

*Built with ❤️ for developers who want powerful AI without the cost.*
