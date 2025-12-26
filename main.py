import os
from dotenv import load_dotenv
from typing import TypedDict, List, Dict
from langgraph.graph import StateGraph, START, END
from langchain_groq import ChatGroq

load_dotenv()

class AgentState(TypedDict):
    job_description: str
    raw_resume: str
    suggestions: str
    keywords: List[str]
    common_questions: Dict[str, str]
    unresolved_questions: List[str]

def advisor_node(state: AgentState):
    """Provides specific suggestions for resume improvement."""
    llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0.2)
    prompt = f"""
    Compare this Resume vs JD. 
    JD: {state['job_description']}
    Resume: {state['raw_resume']}
    Provide 3 specific bullet points to add and 5 keywords to include.
    """
    res = llm.invoke(prompt)
    kw_prompt = f"List 5 technical keywords from this JD: {state['job_description']}"
    kws = llm.invoke(kw_prompt).content.split(",")
    return {"suggestions": res.content, "keywords": [k.strip() for k in kws]}

def form_filler_node(state: AgentState):
    """Semantic Matcher for portal questions."""
    llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0)
    portal_questions = ["Are you authorized to work in the US?", "Experience with Python?"]
    memory_context = str(state.get('common_questions', {}))
    prompt = f"Memory: {memory_context}\nPortal Questions: {portal_questions}\nWhich are unknown? Return list or 'NONE'."
    response = llm.invoke(prompt)
    unresolved = [] if "NONE" in response.content else [q.strip() for q in response.content.split(",")]
    return {"unresolved_questions": unresolved}

workflow = StateGraph(AgentState)
workflow.add_node("advisor", advisor_node)
workflow.add_node("form_filler", form_filler_node)
workflow.add_edge(START, "advisor")
workflow.add_edge("advisor", "form_filler")
workflow.add_edge("form_filler", END)
full_resume_app = workflow.compile()