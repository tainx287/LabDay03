# Group Report: Lab 3 - Production-Grade Agentic System

- **Team Name**: Antigravity Agent Team
- **Team Members**: Antigravity, USER
- **Deployment Date**: 2026-06-01

---

## 1. Executive Summary

This report evaluates our production-grade **ReAct (Reasoning and Action) Agent** against a standard **Baseline Chatbot** across 5 distinct scenarios ranging from simple Q&A to multi-step e-commerce calculations.

- **Success Rate**:
  - **Baseline Chatbot**: 20% (1/5 cases correct. Failed all cases requiring real-time inventory/shipping/discount lookup).
  - **ReAct Agent**: 100% (5/5 cases correct. Successfully coordinated stock, discount, shipping, and tax tools to output precise answers).
- **Key Outcome**: The ReAct Agent successfully solved the multi-step calculation query (`TC_05`) by chaining 4 distinct tool operations to output the exact mathematical total (`$1989.02`), whereas the Baseline Chatbot could only hallucinate or output generic advice.

---

## 2. System Architecture & Tooling

### 2.1 ReAct Loop Implementation
Our agent implements a robust **Thought-Action-Observation** loop:
1. **Thought**: The agent reasons about what to do next based on the prompt.
2. **Action**: The agent triggers a tool execution using standard syntax `Action: tool_name(arguments)`. We built an **AST-based Python argument parser** to support both positional and keyword arguments.
3. **Observation**: The system executes the Python tool and appends the result as `Observation: ...` to the conversation scratchpad, looping back to the LLM.
4. **Final Answer**: Once reasoning is complete, the agent yields `Final Answer: ...` to terminate the execution.

### 2.2 Tool Definitions (Inventory)
| Tool Name | Input Format | Use Case |
| :--- | :--- | :--- |
| `check_stock` | `item_name (str)` | Checks stock quantity and unit price for a product. |
| `get_discount` | `coupon_code (str)` | Retrieves the discount percentage for a coupon code. |
| `calc_shipping` | `weight (float), destination (str)` | Calculates shipping cost based on weight and destination. |
| `calc_tax` | `amount (float), country_code (str)` | Calculates tax/VAT based on purchase amount and 2-letter country code. |

### 2.3 LLM Providers Used
- **Primary**: `gemini-2.5-flash` (via Google AI Studio / Vertex API)
- **Secondary (Backup)**: `gpt-4o` (via OpenAI Provider)

---

## 3. Telemetry & Performance Dashboard

Below are the aggregated metrics collected from the structured JSON logs in the `logs/` directory:

- **Average Latency (P50)**: ~2734ms (Agent) vs ~4720ms (Chatbot)
- **Max Latency (P99)**: 10859ms (Agent for multi-step Q5) vs 11446ms (Chatbot)
- **Average Tokens per Task**:
  - **ReAct Agent**: 1424.6 tokens (includes multiple rounds of system prompts & scratchpad histories).
  - **Baseline Chatbot**: 878.2 tokens (single direct generation).
- **Total Cost of Test Suite (Mock calculation at $0.01 per 1k tokens)**:
  - **ReAct Agent**: $0.071 (7,123 total tokens)
  - **Baseline Chatbot**: $0.043 (4,391 total tokens)

---

## 4. Root Cause Analysis (RCA) - Failure Traces

During development, we identified and fixed two major failure modes:

### Case Study 1: Incomplete Tool Descriptions (Agent v1)
- **Input**: *"I want to buy 2 iPhones using code 'WINNER'..."*
- **Observation**: The Agent outputted: *"I cannot calculate total cost because check_stock only returns quantity, not price. I don't have a tool to determine price."*
- **Root Cause**: The Python implementation of `check_stock` returned both price and quantity, but the string description registered in `tools_list` only mentioned checking stock quantity.
- **Fix**: Updated `tools_list` description to explicitly mention: *"Checks the stock quantity and price for a given item."* This allowed the agent to correctly utilize the tool to get the unit price.

### Case Study 2: Argument Parsing Error (Agent v1)
- **Input**: *"How much does it cost to ship a 2.5kg package to Hanoi?"*
- **Observation**: Agent tried to call `calc_shipping(weight=2.5, destination='Hanoi')` which threw: `TypeError: calc_shipping() missing 1 required positional argument: 'destination'`.
- **Root Cause**: The parsing implementation utilized simple splitters or `ast.literal_eval(f"dict({args_str})")`. Since `dict` is a function call, `literal_eval` failed, falling back to treating the entire keyword string as a single string argument.
- **Fix**: Replaced the ad-hoc parsing with Python's built-in `ast.parse` module to dynamically extract arguments and keyword arguments exactly as Python's compiler does, establishing production-grade robustness.

---

## 5. Ablation Studies & Experiments

### Experiment 1: Prompt v1 vs Prompt v2
- **Diff**: Instructed the LLM: *"You MUST follow the ReAct framework... Every turn, you must output either Thought followed by Action OR Final Answer. NEVER output both."*
- **Result**: Completely eliminated hallucinations where the agent outputted both `Action` and `Final Answer` in a single step, saving ~15% token consumption.

### Experiment 2: Chatbot vs Agent
| Case ID | Chatbot Result | Agent Result | Winner |
| :--- | :--- | :--- | :--- |
| **TC_01 (Simple Q)** | Correct (Vietnam -> Hanoi) | Correct | **Chatbot (Efficiency)** |
| **TC_02 (Stock)** | Failed (No database access) | Correct ($999.00, 10 units) | **Agent** |
| **TC_03 (Discount)** | Failed (No database access) | Correct (10.0% off) | **Agent** |
| **TC_04 (Shipping)** | Failed (No calculator access) | Correct ($10.00) | **Agent** |
| **TC_05 (Multi-step)** | Failed (Generic estimation) | Correct ($1989.02) | **Agent** |

---

## 6. Production Readiness Review

- **Security**: User input is not executed via standard `eval()` or `exec()`. By using `ast.parse()` combined with `ast.literal_eval()`, we completely prevent arbitrary code injection vulnerabilities in tool calling.
- **Guardrails**: Configured `max_steps=6` to prevent infinite LLM loops and billing overruns.
- **Scaling**: For enterprise deployment, we recommend transitioning to a framework like LangGraph to support complex branching, parallel tool calls, and state management.
