from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
# Use the newer class to avoid the "deprecated" warning
from transformers import AutoModelForImageTextToText, AutoProcessor
from qwen_vl_utils import process_vision_info
import torch
import uvicorn

app = FastAPI()

print("🚀 Loading Qwen2.5-VL... (This stays resident in GPU memory)")

# CHANGED: 'AutoModelForImageTextToText' and 'dtype'
model = AutoModelForImageTextToText.from_pretrained(
    "Qwen/Qwen2.5-VL-7B-Instruct",
    dtype=torch.float16,              # <--- Changed from 'torch_dtype' to 'dtype'
    device_map="auto",
    trust_remote_code=True
)

processor = AutoProcessor.from_pretrained("Qwen/Qwen2.5-VL-7B-Instruct", trust_remote_code=True)
print("✅ Model loaded successfully!")

class ImageRequest(BaseModel):
    image_base64: str
    prompt: str = "Analyze this chart/image in detail. Extract data trends, labels, and key insights."

@app.post("/analyze")
async def analyze_image(req: ImageRequest):
    try:
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image", "image": f"data:image;base64,{req.image_base64}"},
                    {"type": "text", "text": req.prompt},
                ],
            }
        ]
        
        text = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        image_inputs, video_inputs = process_vision_info(messages)
        inputs = processor(
            text=[text],
            images=image_inputs,
            padding=True,
            return_tensors="pt",
        ).to("cuda")

        generated_ids = model.generate(**inputs, max_new_tokens=512)
        generated_ids_trimmed = [
            out_ids[len(in_ids):] for in_ids, out_ids in zip(inputs.input_ids, generated_ids)
        ]
        output_text = processor.batch_decode(
            generated_ids_trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False
        )
        
        return {"description": output_text[0]}

    except Exception as e:
        print(f"Error during analysis: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    # Runs on port 8001 (Vision Service)
    uvicorn.run(app, host="0.0.0.0", port=8001)