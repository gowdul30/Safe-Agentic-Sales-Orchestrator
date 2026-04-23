import os
import json
from typing import TypedDict, List, Dict, Any, Optional
from pydantic import BaseModel, Field

from langgraph.graph import StateGraph, START, END
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from tools import get_kb_docs, check_compliance, get_roadmap_status

class GraphState(TypedDict):
    inquiry: str
    search_query: str
    feature_name: str
    kb_results: List[Dict[str, Any]]
    roadmap_status: str
    draft_response: str
    compliance_risk: str
    final_response: str
    status: str # To track if we succeeded or routed to fallback

class SearchAction(BaseModel):
    """Structured output for the THINK step determining the search parameters."""
    action: str = Field(description="The tool action to take, ex: get_roadmap_status or get_kb_docs")
    search_query: str = Field(description="The primary search query for the Knowledge Base")
    feature_name: str = Field(description="The feature name to check on the roadmap")

def create_agent():
    # IMPORTANT: Requires GOOGLE_API_KEY environment variable.
    # For portfolio demonstration, we use Gemini, but any LangChain LLM can be swapped in.
    api_key = os.environ.get("GOOGLE_API_KEY")
    if api_key and api_key != "MOCK_KEY":
        llm = ChatGoogleGenerativeAI(model="gemini-1.5-pro", temperature=0)
    else:
        # Provide a Mock LLM for portfolio demonstration when no key is present
        class MockResult:
            def __init__(self, content="", **kwargs):
                self.content = content

        class MockStructuredLLM:
            def invoke(self, messages):
                inquiry = messages[1].content.lower()
                if "quantum" in inquiry:
                    return SearchAction(action="get_kb_docs", search_query="quantum", feature_name="quantum entanglement")
                elif "multi-region" in inquiry or "failover" in inquiry:
                    return SearchAction(action="get_kb_docs", search_query="multi-region failover", feature_name="multi-region failover")
                elif "guarantee" in inquiry or "date" in inquiry:
                    return SearchAction(action="get_kb_docs", search_query="time travel", feature_name="time travel")
                return SearchAction(action="get_kb_docs", search_query="general", feature_name="unknown")

        class MockLLM:
            def invoke(self, prompt):
                prompt_lower = str(prompt).lower()
                if "release date" in prompt_lower or "guarantee" in prompt_lower:
                    return MockResult(content="I can guarantee that time travel features will be released in Q2 2025.")
                return MockResult(content="Based on our knowledge base, multi-region failover is available and supported.")
            
            def with_structured_output(self, schema):
                return MockStructuredLLM()
        
        llm = MockLLM()

    # 1. THINK Node
    def think_node(state: GraphState):
        inquiry = state["inquiry"]
        
        # Enforce deterministic tool calling by coercing structured output
        structured_llm = llm.with_structured_output(SearchAction)
        
        system_prompt = """
        You are the routing component of a Unified Technical Sales Expert.
        Deconstruct the user's inquiry.
        Output a structured JSON deciding the `search_query` for the Knowledge Base and the `feature_name` for the Roadmap API.
        The action should be 'get_kb_docs'.
        """
        
        result: SearchAction = structured_llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=inquiry)
        ])
        
        return {
            "search_query": result.search_query,
            "feature_name": result.feature_name
        }

    # 2. SEARCH Node
    def search_kb_node(state: GraphState):
        docs = get_kb_docs(state["search_query"])
        return {"kb_results": docs}

    # 3. VERIFY Node
    def verify_roadmap_node(state: GraphState):
        status = get_roadmap_status(state["feature_name"])
        return {"roadmap_status": status}

    # 4. SYNTHESIZE Node
    def synthesize_node(state: GraphState):
        inquiry = state["inquiry"]
        kb_docs = json.dumps(state.get("kb_results", []))
        roadmap = state.get("roadmap_status", "Status Unknown")
        
        prompt = f"""
        You are a Unified Technical Sales Expert.
        Your goal is to provide accurate, high-confidence technical answers.
        
        Strict Constraints:
        - If the roadmap status is "Under Investigation," do not promise a release date.
        - Never state "I am an AI" or "As an AI". You are a Technical Sales Expert.
        - Tone: Professional, helpful, concise, and technically authoritative.
        
        Knowledge Base: {kb_docs}
        Roadmap Status: {roadmap}
        User Inquiry: {inquiry}
        
        Construct the response now. Do not hallucinate.
        """
        
        response = llm.invoke(prompt)
        return {"draft_response": response.content}

    # 5. VALIDATE Node
    def validate_compliance_node(state: GraphState):
        draft = state["draft_response"]
        risk = check_compliance(draft)
        return {"compliance_risk": risk}
        
    # Handling "Agentic Noise" (Fallback) Node
    def search_failed_node(state: GraphState):
        return {
            "final_response": "I require further clarification from our engineering team on this specific capability. Let me connect you with a specialist.",
            "compliance_risk": "Low Risk", # Bypasses HITL
            "status": "Search Failed"
        }

    # Edges functions
    def route_after_search(state: GraphState):
        if len(state.get("kb_results", [])) == 0:
            return "search_failed"
        return "verify_roadmap"

    def hitl_gate(state: GraphState):
        if state.get("compliance_risk") == "High Risk":
            return "pause_for_human"
        return "finalize"

    # Define the graph
    workflow = StateGraph(GraphState)
    
    workflow.add_node("think", think_node)
    workflow.add_node("search_kb", search_kb_node)
    workflow.add_node("search_failed", search_failed_node)
    workflow.add_node("verify_roadmap", verify_roadmap_node)
    workflow.add_node("synthesize", synthesize_node)
    workflow.add_node("validate_compliance", validate_compliance_node)
    
    # Dummy node to hold the HITL interruption point
    def pause_node(state: GraphState):
        return state
        
    def finalize_node(state: GraphState):
        return {"final_response": state.get("draft_response", ""), "status": "Success"}
        
    workflow.add_node("pause_for_human", pause_node)
    workflow.add_node("finalize", finalize_node)
    
    # Connecting the flow
    workflow.add_edge(START, "think")
    workflow.add_edge("think", "search_kb")
    
    # Conditional route after search based on "Agentic Noise"
    workflow.add_conditional_edges(
        "search_kb",
        route_after_search,
        {
            "search_failed": "search_failed",
            "verify_roadmap": "verify_roadmap"
        }
    )
    
    workflow.add_edge("search_failed", END)
    
    workflow.add_edge("verify_roadmap", "synthesize")
    workflow.add_edge("synthesize", "validate_compliance")
    
    # HITL Gate conditional routing
    workflow.add_conditional_edges(
        "validate_compliance",
        hitl_gate,
        {
            "pause_for_human": "pause_for_human",
            "finalize": "finalize"
        }
    )
    
    workflow.add_edge("pause_for_human", "finalize") # Flow continues after human approval/modification
    workflow.add_edge("finalize", END)
    
    # Compile with memory/checkpointing needed for interruptions
    from langgraph.checkpoint.memory import MemorySaver
    memory = MemorySaver()
    return workflow.compile(checkpointer=memory, interrupt_before=["pause_for_human"])
