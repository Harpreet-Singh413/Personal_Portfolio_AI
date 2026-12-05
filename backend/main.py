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


load_dotenv()
my_api_key = os.getenv("GROQ_API_KEY")
if not my_api_key:
    raise ValueError("API error occurred!!")

client = AsyncGroq(api_key = my_api_key)

model = "openai/gpt-oss-20b"

#Reading and parsing resume 
resume_path = Path(__file__).resolve().parent / "Harpreet_Singh_Resume.pdf"
reader = PdfReader(str(resume_path))
resume_text = ""
for page in reader.pages:
    resume_text += page.extract_text() + "\n"

class Education(BaseModel):
    education_name : str
    marks_or_percentage : float | int | str | None = None
    duration : str | None = None 

class Experiences(BaseModel):
    company : str
    role : str
    duration : list[str] = []
    description : str | None = None
    skills_used : list[str] = []


class Resume(BaseModel):
    name : str 
    email : str | None = None
    total_experience_yrs : float | int | None = None
    skills : list[str] = []
    experiences : list[Experiences] = []
    educations : list[Education] = []
    projects : list[str] = []
    certifications : list[str] = []

resume_schema = Resume.model_json_schema()


async def parse_resume(resumetxt):
    system_prompt = f"""
        You are an expert resume parser.

        Extract information from the resume based on its meaning,
        not only based on exact section headings.

        Different resumes may use different headings.

        For example:
        - Experience
        - Professional Experience
        - Work History
        - Employment
        - Internships

        These may all contain relevant experience.

        Skills may also appear in the skills section, work experience,
        internships or projects.

        Return ONLY valid JSON matching this schema:

        {resume_schema}

        Important rules:

        1. Do not invent information.
        2. If a value is not available, return null.
        3. If a list has no information, return an empty list.
        4. Include internships inside experiences.
        5. Extract skills mentioned across the entire resume.
    """

    user_prompt = f"""
        Parse the following resume
        {resumetxt}
    """
    response_format = {
        "type" : "json_object"
    }

    message_system = {"role" : "system" , "content" : system_prompt}
    message_user = {"role" : "user" , "content" : user_prompt}

    messages = [message_system , message_user]

    res = await client.chat.completions.create(
        model=model,
        messages=messages,
        response_format=response_format,
        reasoning_effort="low",
        max_completion_tokens=4096,
        temperature=0,
    )

    ans = res.choices[0].message.content
    datafile = json.loads(ans)
    resume = Resume(**datafile)
    return resume


#use the data to answer the question
class Chat_request(BaseModel):
    question : str

async def ask_llm(user_prompt , resume_data):
    sys_prompt = f"""
        You are Harpreet Singh's portfolio assistant.
        Use ONLY the provided resume data.
        Never invent or assume facts.
        If information is missing, say you don't have it.
        Answer concisely and professionally.

        Resume:
        {resume_data.model_dump_json()}
    """

    system_msg = {"role" : "system" , "content" : sys_prompt}
    user_msg = {"role" : "user" , "content" : user_prompt}
    messages = [system_msg , user_msg]
    return await client.chat.completions.create(model = model , messages = messages , stream = True)

extracted_data = None


@asynccontextmanager
async def lifespan(app: FastAPI):

    global extracted_data

    print("Parsing resume...")

    extracted_data = await parse_resume(resume_text)

    print("Resume parsed successfully.")

    yield


app = FastAPI(lifespan=lifespan)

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
async def chat(question : Chat_request):
    response = await ask_llm(question.question , extracted_data)
    return StreamingResponse(
        groq_stream(response),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection" : "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )
    