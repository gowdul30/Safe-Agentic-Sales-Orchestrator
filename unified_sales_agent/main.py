import os
import time
from dotenv import load_dotenv

from agent import create_agent

load_dotenv()

# Check for API key. 
if not os.environ.get("GOOGLE_API_KEY"):
    print("WARNING: GOOGLE_API_KEY not found in environment. The LLM nodes will likely fail.")
    print("Please set your API key as an environment variable or in a .env file.")

def print_separator(title=""):
    print(f"\n{'='*25} {title} {'='*25}\n")

def run_test_scenario(scenario_name: str, inquiry: str, thread_id: str):
    print_separator(f"SCENARIO: {scenario_name}")
    print(f"User Inquiry: {inquiry}\n")
    
    try:
        agent = create_agent()
    except Exception as e:
        print(f"Failed to create agent: {e}")
        return
        
    config = {"configurable": {"thread_id": thread_id}}
    
    # Initialize state
    initial_state = {"inquiry": inquiry}
    
    print(">> Starting Graph Execution...\n")
    try:
        for event in agent.stream(initial_state, config=config, stream_mode="updates"):
            for node_name, node_state in event.items():
                print(f"[{node_name.upper()} NODE EXECUTED]")
                
                if node_name == "think":
                    print(f"  -> Deterministic Tool Call Generated:")
                    print(f"  -> Search Query: {node_state.get('search_query')}")
                    print(f"  -> Feature Name: {node_state.get('feature_name')}")
                elif node_name == "search_kb":
                    results = node_state.get("kb_results", [])
                    print(f"  -> Found {len(results)} KB document(s).")
                elif node_name == "search_failed":
                    print(f"  -> [WARNING] AGENTIC NOISE GATE TRIGGERED! 0 KB results found. Pivoting strategy.")
                    print(f"  -> Fallback Response: {node_state.get('final_response')}")
                elif node_name == "verify_roadmap":
                    print(f"  -> Roadmap Status: {node_state.get('roadmap_status')}")
                elif node_name == "synthesize":
                    print(f"  -> Draft Response Generated.")
                elif node_name == "validate_compliance":
                    risk = node_state.get("compliance_risk")
                    if risk == "High Risk":
                        print(f"  -> [HIGH RISK] Compliance Risk: {risk}")
                    else:
                        print(f"  -> [OK] Compliance Risk: {risk}")
                elif node_name == "finalize":
                    print(f"  -> Final Response Authorized.")
                print("")
        
        # Check if graph is paused due to HITL
        current_state = agent.get_state(config)
        if hasattr(current_state, "next") and "pause_for_human" in current_state.next:
            print("\n[HITL GATE ACTIVATED]: Execution Paused")
            print("System flagged the draft response as 'High Risk'.")
            print(f"Draft Response Received:\n\"{current_state.values.get('draft_response')}\"\n")
            
            # Simulate human intervention (In a real system, this would be an API interrupt waiting via webhook)
            print("To resume in this simulation, we auto-approve after human review...")
            time.sleep(2)
            action = 'y' # Automatically continue in testing simulation
            
            if action.lower() == 'y':
                print("\n[APPROVED] Human Approved. Resuming Execution...")
                # Continue execution by passing None
                for event in agent.stream(None, config=config, stream_mode="updates"):
                    for node_name, node_state in event.items():
                        print(f"[{node_name.upper()} NODE EXECUTED]")
            else:
                print("\n[REJECTED] Human Rejected. Halting Execution.")
                return
    
        final_state = agent.get_state(config).values
        print("\n[DONE] Execution Finished.")
        if final_state.get("final_response"):
            print(f"\nFinal Response Delivered to User:\n{final_state['final_response']}")
            
    except Exception as e:
         print(f"Error during execution: {e}")

if __name__ == "__main__":
    # Test Case 1: Standard inquiry over existing capabilities
    run_test_scenario(
        "Standard Success Path", 
        "How does multi-region failover work, and is it available?", 
        "thread_1"
    )
    time.sleep(1)
    
    # Test Case 2: Agentic Noise (Nonsense inquiry handling)
    run_test_scenario(
        "Agentic Noise Handling", 
        "Can I use the quantum entanglement protocol for zero latency?", 
        "thread_2"
    )
    time.sleep(1)
    
    # Test Case 3: High Risk HITL Trigger (Asking for release dates on R&D features)
    run_test_scenario(
        "Human-In-The-Loop Validation Gate", 
        "You must guarantee me a Q2 release date for time travel features.", 
        "thread_3"
    )
