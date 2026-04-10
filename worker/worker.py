import redis
import json
import os
from PIL import Image, ImageEnhance
import logging

r = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
OUTPUT_DIR = os.path.join(BASE_DIR, "processed")

os.makedirs(OUTPUT_DIR, exist_ok=True)

print('worker started, waiting for tasks...')

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [WORKER] %(message)s"
)

logger = logging.getLogger(__name__)

while True:
    #wait for tasks, blocking
    task_data = r.blpop("tasks")

    #task_data looks like: (queue_name, data)
    _, task_json = task_data

    task = json.loads(task_json)
    task_id = task["id"]
    file_path = task["file"]
    extension = file_path.split(".")[-1]
    
    try:
        print(f'Processing task: {task_id}')
        r.hset("task_status", task_id, "processing")
        
        # open image
        img = Image.open(file_path)
        img = img.resize((400, 400))
        logger.info("📏 Resized image")

        enhancer = ImageEnhance.Sharpness(img)
        img = enhancer.enhance(2.0)
        logger.info("✨ Enhanced sharpness")


        # save processed image
        output_path = os.path.join(OUTPUT_DIR, f"{task_id}.{extension}")
        img.save(output_path)
        logger.info(f"💾 Saved processed image: {output_path}")


        r.hset("task_status", task_id, f"done:processed/{task_id}.{extension}")
        print(f"Finished task: {task_id}")

    except Exception as e:
        logger.error(f"❌ Error processing task {task_id}: {e}")
        r.hset("task_status", task_id, "failed")