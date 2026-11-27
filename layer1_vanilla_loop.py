#!/usr/bin/env python3
"""
Layer 1: The Vanilla Agent Loop (Zero External Frameworks)
----------------------------------------------------------
THE CORE LESSON:
An AI Agent is NOT magic. It is literally a Python `while` loop that:
1. Gives the model a goal + a list of tools it can call.
2. Lets the model reply with a "tool call" (in JSON).
3. Executes that Python function in the real world.
4. Feeds the result back into the model's memory (context).
5. Repeats until the model says "I am done!".

This file runs completely out-of-the-box with standard Python 3.
It uses an educational mock engine so anyone can test it with 0 API keys.
"""

import json
import time

# ============================================================================
# STEP 1: DEFINE REAL-WORLD TOOLS (Standard Python Functions)
# ============================================================================

def get_crypto_price(ticker: str) -> dict:
    """Simulates looking up live market price."""
    prices = {"BTC": 98450.00, "ETH": 3450.50, "SOL": 215.20}
    price = prices.get(ticker.upper(), 100.0)
    return {"ticker": ticker.upper(), "price_usd": price, "timestamp": "2026-11-24T22:40:00Z"}

def calculate_budget(total_capital: float, target_allocation_pct: float) -> dict:
    """Calculates allocation amount based on percentage."""
    amount = total_capital * (target_allocation_pct / 100.0)
    return {"total_capital": total_capital, "allocated_usd": amount, "pct": target_allocation_pct}

def save_decision_log(filename: str, report_text: str) -> dict:
    """Saves final report to a text file."""
    print(f"\n[REAL WORLD ACTION] Writing report to '{filename}'...")
    with open(filename, "w", encoding="utf-8") as f:
        f.write(report_text)
    return {"status": "success", "bytes_written": len(report_text), "file": filename}

# Registry of available tools mapped to Python callables
TOOL_REGISTRY = {
    "get_crypto_price": get_crypto_price,
    "calculate_budget": calculate_budget,
    "save_decision_log": save_decision_log
}

TOOL_DEFINITIONS = [
    {
        "name": "get_crypto_price",
        "description": "Fetch current price for BTC, ETH, or SOL",
        "parameters": {"ticker": "string"}
    },
    {
        "name": "calculate_budget",
        "description": "Calculate allocation in USD given total capital and percentage",
        "parameters": {"total_capital": "float", "target_allocation_pct": "float"}
    },
    {
        "name": "save_decision_log",
        "description": "Save decision log or summary text to local file",
        "parameters": {"filename": "string", "report_text": "string"}
    }
]

# ============================================================================
# STEP 2: SIMULATED MODEL BRAIN (Demonstrating how LLMs output Tool Calls)
# ============================================================================

def mock_llm_brain(messages: list) -> dict:
    """
    In production, this is a call to Claude, OpenAI, Gemini, or local Ollama.
    The LLM inspects message history and decides whether to call a tool or reply.
    """
    iteration = len([m for m in messages if m["role"] == "tool_response"])
    
    if iteration == 0:
        # Step 1: LLM decides to fetch BTC price
        return {
            "thought": "I need to check BTC price to formulate the portfolio decision.",
            "tool_call": {"name": "get_crypto_price", "args": {"ticker": "BTC"}}
        }
    elif iteration == 1:
        # Step 2: LLM has price, now calculates 25% allocation on $10,000 capital
        return {
            "thought": "BTC price is $98,450. Now I calculate the 25% allocation of $10,000.",
            "tool_call": {"name": "calculate_budget", "args": {"total_capital": 10000.0, "target_allocation_pct": 25.0}}
        }
    elif iteration == 2:
        # Step 3: LLM saves the strategy to a file
        return {
            "thought": "Now I will persist the strategy to 'btc_allocation_report.txt'.",
            "tool_call": {
                "name": "save_decision_log",
                "args": {
                    "filename": "btc_allocation_report.txt",
                    "report_text": "PORTFOLIO DECISION: Allocate $2,500.00 (25%) into BTC at $98,450 USD."
                }
            }
        }
    else:
        # Step 4: Done! Deliver final message to user
        return {
            "thought": "All steps executed successfully. Informing the user.",
            "final_answer": "Done! BTC price retrieved ($98,450), 25% allocation calculated ($2,500), and report saved to 'btc_allocation_report.txt'."
        }

# ============================================================================
# STEP 3: THE AUTONOMOUS AGENT LOOP (The Heart of All AI Agents)
# ============================================================================

def run_agent(goal: str, max_turns: int = 5):
    print("=" * 70)
    print(f"🎯 AGENT GOAL: {goal}")
    print("=" * 70)
    
    # 1. Initialize Context / Memory
    messages = [{"role": "user", "content": goal}]
    
    turn = 1
    while turn <= max_turns:
        print(f"\n🔄 --- LOOP ITERATION {turn} ---")
        time.sleep(0.4)
        
        # 2. Query the Model
        response = mock_llm_brain(messages)
        print(f"🧠 [THOUGHT]: {response['thought']}")
        
        # 3. Check for Termination (Did the model finish?)
        if "final_answer" in response:
            print(f"\n🎉 [FINAL RESULT]: {response['final_answer']}")
            return response["final_answer"]
        
        # 4. Execute the Tool Call (Deterministic Layer 2 Glue)
        tool_call = response["tool_call"]
        fn_name = tool_call["name"]
        fn_args = tool_call["args"]
        print(f"🛠️  [TOOL CALL]: Calling '{fn_name}' with args {fn_args}")
        
        # Look up function and execute
        tool_fn = TOOL_REGISTRY[fn_name]
        tool_output = tool_fn(**fn_args)
        print(f"📥 [OBSERVATION]: Output = {json.dumps(tool_output)}")
        
        # 5. Feed Tool Observation back into Agent Memory for next turn
        messages.append({"role": "assistant_thought", "content": response["thought"]})
        messages.append({"role": "tool_call", "name": fn_name, "args": fn_args})
        messages.append({"role": "tool_response", "output": tool_output})
        
        turn += 1

if __name__ == "__main__":
    run_agent("Check BTC price, compute 25% allocation of $10,000, and save a report.")
