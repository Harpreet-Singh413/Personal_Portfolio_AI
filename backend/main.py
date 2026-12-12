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
from fastembed import TextEmbedding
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


def build_documents(kb):
    docs = []

    if "personal_information" in kb:
        lines = ["Harpreet Singh Personal Information & Contact Details:"]
        for k, v in kb["personal_information"].items():
            if v is not None:
                lines.append(f"{k.replace('_', ' ').title()}: {v}")
        docs.append({"category": "personal_information", "text": "\n".join(lines)})

    if "professional_summary" in kb:
        docs.append({
            "category": "professional_summary",
            "text": f"Harpreet Singh Professional Summary:\n{kb['professional_summary']}",
        })

    if "experience" in kb:
        for exp in kb["experience"]:
            resps = "\n".join(f"- {r}" for r in exp.get("responsibilities", []))
            docs.append({
                "category": "experience",
                "text": (
                    f"Harpreet Singh Work Experience & Internship:\n"
                    f"Role: {exp.get('role')} at {exp.get('organization')} "
                    f"({exp.get('start_date')} to {exp.get('end_date')})\n"
                    f"Responsibilities:\n{resps}"
                ),
            })

    if "projects" in kb:
        overview_lines = [f"Harpreet Singh Projects Portfolio ({len(kb['projects'])} projects):"]
        for idx, proj in enumerate(kb["projects"], 1):
            techs = ", ".join(proj.get("technologies", []))
            overview_lines.append(
                f"{idx}. {proj.get('name')} — {proj.get('subtitle')} ({proj.get('year')}) | Technologies: {techs}"
            )
            desc = "\n".join(f"- {d}" for d in proj.get("description", []))
            docs.append({
                "category": "projects",
                "text": (
                    f"Harpreet Singh Project: {proj.get('name')} — {proj.get('subtitle')} ({proj.get('year')})\n"
                    f"Technologies: {techs}\n"
                    f"Details:\n{desc}"
                ),
            })
        docs.append({"category": "projects_overview", "text": "\n".join(overview_lines)})

    if "technical_skills" in kb:
        lines = ["Harpreet Singh Technical Skills & Technologies:"]
        for cat, items in kb["technical_skills"].items():
            lines.append(f"{cat.replace('_', ' ').title()}: {', '.join(items)}")
        docs.append({"category": "technical_skills", "text": "\n".join(lines)})

    if "education" in kb:
        lines = ["Harpreet Singh Education & Academic Background:"]
        for edu in kb["education"]:
            score = (
                f"CGPA: {edu['last_semester_cgpa']}"
                if "last_semester_cgpa" in edu
                else f"Percentage: {edu.get('percentage')}%"
            )
            lines.append(
                f"- {edu.get('qualification')} at {edu.get('institution')} "
                f"({edu.get('start_year')}–{edu.get('end_year')}), {score}"
            )
        docs.append({"category": "education", "text": "\n".join(lines)})

    if "additional_information" in kb:
        add = kb["additional_information"]
        lines = ["Harpreet Singh Additional Information, Activities, Soft Skills & Languages:"]
        if add.get("activities"):
            lines.append("Activities: " + "; ".join(add["activities"]))
        if add.get("soft_skills"):
            lines.append("Soft Skills: " + ", ".join(add["soft_skills"]))
        if add.get("languages"):
            langs = ", ".join(f"{l['name']} ({l['proficiency']})" for l in add["languages"])
            lines.append("Languages: " + langs)
        docs.append({"category": "additional_information", "text": "\n".join(lines)})

    handled = {
        "personal_information",
        "professional_summary",
        "experience",
        "projects",
        "technical_skills",
        "education",
        "additional_information",
        "metadata",
    }
    for section, content in kb.items():
        if section not in handled:
            docs.append({"category": section, "text": json_to_text({section: content})})

    return docs


documents = build_documents(knowledge_base)

knowledge_text = [doc["text"] for doc in documents]


print(f"Loaded {len(documents)} documents")



# create embeddings :

em_model = TextEmbedding(
    model_name="sentence-transformers/all-MiniLM-L6-v2",
    cache_dir=os.getenv("FASTEMBED_CACHE_PATH"),
    threads=1,
)

v1_doc = list(em_model.embed(knowledge_text))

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

def search(query , k = 4):
    v_query = next(em_model.embed([query])).tolist()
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

    results = search(query, 4)

    context_chunks = [result.payload["text"] for result in results]
    categories = {result.payload.get("category") for result in results}

    if "project" in query.lower() or "projects_overview" in categories:
        for doc in documents:
            if doc["category"] in ("projects_overview", "projects") and doc["text"] not in context_chunks:
                context_chunks.append(doc["text"])

    context = "\n\n".join(context_chunks)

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
    