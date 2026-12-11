from fastapi import FastAPI
from dotenv import load_dotenv
from groq import AsyncGroq
from pypdf import PdfReader
from pydantic import BaseModel
import json
from pathlib import Path
from fastapi.responses import StreamingResponse
import os
from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from sentence_transformers import SentenceTransformer
import asyncio
import json

load_dotenv()
my_api_key = os.getenv("GROQ_API_KEY")
if not my_api_key:
    raise ValueError("API error occurred!!")

client = AsyncGroq(api_key = my_api_key)

model = "openai/gpt-oss-20b"

QDRANT_URL = os.getenv("QDRANT_URL")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not QDRANT_URL:
    raise ValueError("QDRANT_URL is not set!")

#create collection : 
qdrant_client = QdrantClient(
    url = QDRANT_URL,
    api_key = QDRANT_API_KEY
)

print("connected to qdrant")


collection_name = "Harry Knowledge base"
embedding_size = 384

if qdrant_client.collection_exists(collection_name):
    print("deleting the collection which already exists")
    qdrant_client.delete_collection(collection_name)

qdrant_client.create_collection(
    collection_name = collection_name,
    vectors_config = VectorParams(size = embedding_size , distance = Distance.COSINE),
)

print("created collection named : " , collection_name)


# load knowledge from file:
kb_path = Path(__file__).resolve().parent / "knowledge_base.json"
with open(kb_path, "r", encoding="utf-8") as f:
    knowledge_base = json.load(f)


def json_to_text(data, parent_key=""):

    text = []

    if isinstance(data, dict):

        for key, value in data.items():

            section = key.replace("_", " ").title()

            text.append(f"\n{section}:")

            text.append(json_to_text(value, section))

    elif isinstance(data, list):

        for item in data:
            text.append(json_to_text(item, parent_key))

    else:
        text.append(f"{parent_key}: {data}")

    return "\n".join(text)


documents = []
for section, content in knowledge_base.items():

    text = json_to_text({section: content})

    documents.append({
        "text": text,
        "category": section
    })

knowledge_text = [doc["text"] for doc in documents]


print(f"Loaded {len(documents)} documents")



# create embeddings :

em_model = SentenceTransformer("all-MiniLM-L6-v2")

v1_doc = em_model.encode(knowledge_text)

print("Generated embeddings of kb of size : " , len(v1_doc))


#create qdrant points :
points = []

for i,embeddings in enumerate(v1_doc):
    point = PointStruct(
        id = i + 1,
        vector = embeddings.tolist(),
        payload = {
            "text" : documents[i]["text"],
            "category" : documents[i]["category"]
        }
    )
    points.append(point)

#upload points to qdrant:
qdrant_client.upsert(
    collection_name = collection_name,
    points = points
)

print("uploaded to qdrant....")

# search in qdrant for relevant point:

class Chat_request(BaseModel):
    question : str

def search(query , k = 2):
    v_query = em_model.encode(query)
    results = qdrant_client.query_points(
        collection_name = collection_name,
        query = v_query,
        limit = k,
        with_payload = True
    ).points
    return results
 

#use the data to answer the question


async def ask_llm(user_prompt , context):
    sys_prompt = f"""
        You are Harpreet Singh's portfolio assistant.
        Use ONLY the provided context.
        Never invent or assume facts.
        If information is missing, say you don't have it.
        Answer concisely and professionally.

        Context:
        {context}
    """

    system_msg = {"role" : "system" , "content" : sys_prompt}
    user_msg = {"role" : "user" , "content" : user_prompt}
    messages = [system_msg , user_msg]
    response = await client.chat.completions.create(model = model , messages = messages , stream = True)
    return response


# api 

app = FastAPI()

allowed_origins = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS" , "").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {
        "greeting" : "hello fastapi"
    }


@app.api_route("/health" , methods = ["GET" , "HEAD"])
def health():
    return {
        "status" : "ok"
    }


async def groq_stream(stream):
    async for chunk in stream:
        content = chunk.choices[0].delta.content
        if content:
            yield f"data: {json.dumps({'token': content})}\n\n"
    yield "data: [DONE]\n\n"

@app.post("/chat")
async def chat(request: Chat_request):

    query = request.question

    results = search(query, 3)

    context = "\n".join(
        result.payload["text"]
        for result in results
    )

    # Get Groq stream
    response = await ask_llm(query, context)

    return StreamingResponse(
        groq_stream(response),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )
    