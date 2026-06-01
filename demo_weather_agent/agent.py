import re
import ast
import json
import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
from typing import List, Dict, Any, Optional
from src.core.llm_provider import LLMProvider

class DemoReActAgent:
    def __init__(self, llm: LLMProvider, tools: List[Dict[str, Any]], max_steps: int = 5):
        self.llm = llm
        self.tools = tools
        self.max_steps = max_steps
        self.history = []

    def get_system_prompt(self, weak_prompt: bool = False) -> str:
        tool_descriptions = "\n".join([f"- {t['name']}: {t['description']}" for t in self.tools])
        
        if weak_prompt:
            # A weak system prompt that doesn't enforce strict rules or sequence, leading to errors
            return f"""You are a helpful assistant. You have access to these tools:
{tool_descriptions}

Use this format:
Thought: your reasoning.
Action: tool_name(arguments)
Observation: the result of calling the tool.
Final Answer: your final conclusion.
"""
        else:
            # A strong prompt that enforces correct sequence and prevents guessing
            return f"""You are a precise weather and outfit assistant. You have access to these tools:
{tool_descriptions}

You MUST follow the ReAct framework. Your response MUST follow this structure exactly:
Thought: Describe your reasoning for the current step.
Action: tool_name(arguments)
Observation: Wait for the system response.

Once you have gathered enough information, output:
Final Answer: Your final response.

CRITICAL RULES:
1. You MUST call `get_weather` first to retrieve the current conditions for the destination before calling `recommend_outfit`.
2. Do NOT guess the weather, temperature, or conditions. If you do not have the observation from `get_weather` yet, you MUST query it.
3. Every turn, you must output either Thought followed by Action OR Final Answer. Never both.
"""

    def run(self, user_input: str, weak_prompt: bool = False) -> str:
        scratchpad = ""
        steps = 0
        self.history = []

        print(f"\n[RUNNING] Running Agent on: '{user_input}' (Weak Prompt: {weak_prompt})")
        print("-" * 60)

        while steps < self.max_steps:
            prompt = f"User Input: {user_input}\n\nScratchpad:\n{scratchpad}\n"
            system_prompt = self.get_system_prompt(weak_prompt=weak_prompt)
            
            response = self.llm.generate(prompt, system_prompt=system_prompt)
            content = response.get("content", "").strip()
            
            # Print Thought & Action
            print(f"\033[94m[Step {steps + 1} - LLM Response]\033[0m\n{content}\n")
            
            scratchpad += f"\n{content}"
            self.history.append({"role": "assistant", "content": content})

            if "Final Answer:" in content:
                final_answer = content.split("Final Answer:")[-1].strip()
                print(f"\033[92m[FINAL ANSWER]\033[0m: {final_answer}\n")
                return final_answer

            # Parse Action
            action_match = re.search(r"Action:\s*(\w+)\((.*)\)", content)
            if action_match:
                tool_name = action_match.group(1).strip()
                tool_args = action_match.group(2).strip()
                
                # Execute tool
                observation = self._execute_tool(tool_name, tool_args)
                print(f"\033[93m[TOOL CALL]\033[0m: {tool_name}({tool_args}) -> \033[95m[OBSERVATION]\033[0m: {observation}\n")
                
                scratchpad += f"\nObservation: {observation}"
                self.history.append({"role": "system", "content": f"Observation: {observation}"})
            else:
                print("\033[91m[Warning]\033[0m: No Action or Final Answer detected.")
                return content

            steps += 1
            
        print("\033[91m[TIMEOUT]\033[0m: Maximum steps exceeded.")
        return "Error: Timeout."

    def _execute_tool(self, tool_name: str, args: str) -> str:
        for tool in self.tools:
            if tool['name'] == tool_name:
                func = tool.get('func')
                if not func:
                    return f"Tool {tool_name} has no executable function."
                
                args_str = args.strip()
                if not args_str:
                    try:
                        return str(func())
                    except Exception as e:
                        return f"Error: {e}"

                # Parse arguments dynamically
                try:
                    parsed_ast = ast.parse(f"dummy({args_str})")
                    call_node = parsed_ast.body[0].value
                    
                    pos_args = [ast.literal_eval(arg) for arg in call_node.args]
                    kw_args = {kw.arg: ast.literal_eval(kw.value) for kw in call_node.keywords}
                    
                    return str(func(*pos_args, **kw_args))
                except Exception as e:
                    return f"Argument Parsing Error: {e}"

        return f"Tool {tool_name} not found."
