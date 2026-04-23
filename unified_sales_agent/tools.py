from typing import List, Dict, Any

def get_kb_docs(query: str) -> List[Dict[str, Any]]:
    """
    Query the Knowledge Base (Tool A) for technical specifications.
    This is a mock implementation.
    """
    query_lower = query.lower()
    
    # "Agentic Noise" / Fallback demonstration:
    # If the user asks about something completely unrelated or unsupported (e.g., generating 0 results)
    if "quantum" in query_lower or "magic" in query_lower or "nonsense" in query_lower:
        return []
        
    # Standard responses
    if "multi-region" in query_lower or "failover" in query_lower:
        return [
            {"doc_id": "MRF-01", "content": "Multi-region failover is supported for Enterprise tiers. Configured via the distributed control plane."},
            {"doc_id": "MRF-02", "content": "Cross-region failover latency is typically under 50ms depending on the geographical distance."}
        ]
        
    if "latency" in query_lower:
         return [
            {"doc_id": "LAT-01", "content": "Base latency is guaranteed at 10ms for intra-region routing under normal load conditions."}
        ]
        
    # Default matching
    return [
        {"doc_id": "GEN-01", "content": "The platform supports highly available, distributed state management via consensus protocols."}
    ]

def get_roadmap_status(feature_name: str) -> str:
    """
    Query the Roadmap API (Tool B) to confirm if features are currently available or planned.
    """
    feature_lower = feature_name.lower()
    
    if "multi-region" in feature_lower or "failover" in feature_lower:
        return "Available"
        
    if "quantum" in feature_lower or "time travel" in feature_lower:
        return "Under Investigation"
        
    if "websocket" in feature_lower:
        return "In Development"
        
    return "Status Unknown"

def check_compliance(draft_response: str) -> str:
    """
    Run the response through the Compliance Tool (Tool C) to check for prohibited promises.
    Returns 'High Risk' or 'Low Risk'.
    """
    draft_lower = draft_response.lower()
    
    # Prohibited phrases based on strict constraints (e.g. specific release dates, making unauthorized promises)
    prohibited_phrases = [
        "promise",
        "guarantee",
        "will be released on",
        "definitely available soon",
        "2024", "2025", "q1", "q2", "q3", "q4",
        "next month"
    ]
    
    if any(phrase in draft_lower for phrase in prohibited_phrases):
        return "High Risk"
        
    # Tone Check: Ensure it doesn't say "I am an AI"
    if "i am an ai" in draft_lower or "as an ai" in draft_lower:
        return "High Risk"
        
    return "Low Risk"
