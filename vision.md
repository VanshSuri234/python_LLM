# 1. Uninstall vllm (it is the source of the crash)
pip uninstall -y vllm

# 2. Install the standard Hugging Face stack
pip install git+https://github.com/huggingface/transformers
pip install accelerate>=0.26.0
pip install qwen-vl-utils
pip install fastapi uvicorn  # For your APIs
pip install --upgrade git+https://github.com/huggingface/transformers
pip install --upgrade qwen-vl-utils accelerate