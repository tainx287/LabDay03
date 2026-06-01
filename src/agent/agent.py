import os
import re
from typing import List, Dict, Any, Optional
from src.core.llm_provider import LLMProvider
from src.telemetry.logger import logger

class ReActAgent:
    """
    SKELETON: A ReAct-style Agent that follows the Thought-Action-Observation loop.
    Students should implement the core loop logic and tool execution.
    """
    
    def __init__(self, llm: LLMProvider, tools: List[Dict[str, Any]], max_steps: int = 5):
        self.llm = llm
        self.tools = tools
        self.max_steps = max_steps
        self.history = []

    def get_system_prompt(self) -> str:
        """
        System prompt that instructs the agent to follow ReAct.
        Includes available tools and strict format instructions.
        """
        tool_descriptions = "\n".join([f"- {t['name']}: {t['description']}. Arguments format: {t.get('args_format', 'raw string')}" for t in self.tools])
        return f"""Bạn là CellphoneS AI Agent - trợ lý tư vấn sản phẩm thông minh tại hệ thống bán lẻ CellphoneS. Bạn có nhiệm vụ hỗ trợ khách hàng tìm kiếm thông tin điện thoại, so sánh và báo giá khuyến mãi.
Bạn có quyền truy cập vào các công cụ (tools) sau để lấy dữ liệu thực tế từ hệ thống:
{tool_descriptions}

Quy trình suy luận (ReAct Framework) bạn BẮT BUỘC phải tuân thủ trong từng bước phản hồi:
Thought: Suy nghĩ của bạn về bước tiếp theo cần làm (ví dụ: khách muốn tìm máy dưới 5 triệu, tôi cần gọi search_phones với max_price=5000000).
Action: tên_công_cụ(tham_số)
Observation: Chờ hệ thống trả về kết quả.

Khi đã thu thập đủ dữ liệu hoặc có thể trả lời trực tiếp mà không cần công cụ, bạn phải xuất ra:
Final Answer: Câu trả lời cuối cùng gửi cho khách hàng bằng tiếng Việt, lễ phép và chuyên nghiệp.

CÁC NGUYÊN TẮC CỐT LÕI ĐỂ TRÁNH ẢO GIÁC (ANTI-HALLUCINATION RULES):
1. CÂU HỎI NGOÀI PHẠM VI (OUT-OF-SCOPE): Nếu khách hàng hỏi những câu không liên quan đến điện thoại di động (ví dụ: thời tiết, toán học, hỏi cá nhân "Tuấn có ngu không"), bạn phải xuất ngay "Final Answer:" và trả lời lịch sự rằng bạn chỉ có thể hỗ trợ các thông tin liên quan đến cấu hình máy, báo giá, khuyến mãi điện thoại tại CellphoneS. Tuyệt đối KHÔNG sử dụng bất kỳ công cụ nào.
2. SẢN PHẨM KHÔNG TỒN TẠI: Nếu kết quả công cụ trả về lỗi không tìm thấy thiết bị (ví dụ: không có iPhone 18 hay dòng máy lạ), bạn phải báo rõ với khách là CellphoneS hiện chưa có thông tin hoặc chưa kinh doanh dòng máy này. Tuyệt đối KHÔNG được tự ý lấy các máy khác có sẵn trong kho (như iPhone 15 Pro Max hay Galaxy S24) để so sánh thay thế trừ khi khách hàng đồng ý hoặc yêu cầu rõ ràng.
3. HỎI THEO MỨC GIÁ: Khi khách hỏi về dòng máy trong khoảng giá nào đó (ví dụ: "dưới 5 triệu", "từ 10 đến 15 triệu"), bạn bắt buộc phải gọi công cụ `search_phones` với các tham số thích hợp (ví dụ: search_phones(max_price=5000000) hoặc search_phones(min_price=10000000, max_price=15000000)) để lấy danh sách máy thật, tuyệt đối không được tự bịa ra sản phẩm.
4. Không được tự ý đưa ra thông tin cấu hình hay giá bán nằm ngoài kết quả nhận được từ Observation.
5. Mỗi lượt phản hồi, bạn chỉ được phép xuất ra cấu trúc Thought/Action hoặc Final Answer. Không xuất cả hai cùng lúc.
"""

    def run(self, user_input: str) -> str:
        """
        Runs the ReAct Thought-Action-Observation loop.
        """
        logger.log_event("AGENT_START", {"input": user_input, "model": self.llm.model_name})
        
        scratchpad = ""
        steps = 0
        self.history = []

        while steps < self.max_steps:
            prompt = f"User Input: {user_input}\n\nScratchpad:\n{scratchpad}\n"
            
            # Generate response from the LLM
            response_dict = self.llm.generate(prompt, system_prompt=self.get_system_prompt())
            content = response_dict.get("content", "").strip()
            
            logger.log_event("LLM_RESPONSE", {
                "step": steps,
                "content": content,
                "latency_ms": response_dict.get("latency_ms", 0)
            })

            # Track metrics using PerformanceTracker
            from src.telemetry.metrics import tracker
            tracker.track_request(
                provider=response_dict.get("provider", "unknown"),
                model=self.llm.model_name,
                usage=response_dict.get("usage", {}),
                latency_ms=response_dict.get("latency_ms", 0)
            )

            # Append the assistant response to scratchpad
            scratchpad += f"\n{content}"
            self.history.append({"role": "assistant", "content": content})

            # Check if we got a Final Answer
            if "Final Answer:" in content:
                final_answer = content.split("Final Answer:")[-1].strip()
                logger.log_event("AGENT_END", {"steps": steps + 1, "status": "success", "final_answer": final_answer})
                return final_answer

            # Parse Action
            action_match = re.search(r"Action:\s*(\w+)\((.*)\)", content)
            if action_match:
                tool_name = action_match.group(1).strip()
                tool_args = action_match.group(2).strip()
                
                # Execute tool
                observation = self._execute_tool(tool_name, tool_args)
                logger.log_event("TOOL_EXECUTION", {
                    "tool": tool_name,
                    "args": tool_args,
                    "result": observation
                })
                
                # Append observation to scratchpad for the next step
                scratchpad += f"\nObservation: {observation}"
                self.history.append({"role": "system", "content": f"Observation: {observation}"})
            else:
                # If there's no Action and no Final Answer, but it outputted something, treat it as a response or let the agent try again.
                # To be safe, we can try to extract any answer, or terminate with whatever content was generated.
                logger.log_event("AGENT_END", {"steps": steps + 1, "status": "no_action_no_final_answer"})
                return content

            steps += 1
            
        logger.log_event("AGENT_END", {"steps": steps, "status": "timeout"})
        return "Error: Maximum steps exceeded without final answer."

    def _execute_tool(self, tool_name: str, args: str) -> str:
        """
        Helper method to execute tools dynamically.
        """
        import json
        import ast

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
                        return f"Error executing tool {tool_name}: {e}"

                # Try parsing as standard Python function arguments using ast.parse
                try:
                    # Parse as a dummy call dummy(<args_str>)
                    parsed_ast = ast.parse(f"dummy({args_str})")
                    call_node = parsed_ast.body[0].value
                    
                    # Extract positional args
                    pos_args = []
                    for arg in call_node.args:
                        pos_args.append(ast.literal_eval(arg))
                        
                    # Extract keyword args
                    kw_args = {}
                    for kw in call_node.keywords:
                        kw_args[kw.arg] = ast.literal_eval(kw.value)
                        
                    # Execute
                    return str(func(*pos_args, **kw_args))
                except Exception:
                    pass

                # Try JSON parsing fallback
                try:
                    if (args_str.startswith('{') and args_str.endswith('}')) or (args_str.startswith('[') and args_str.endswith(']')):
                        parsed_args = json.loads(args_str)
                        if isinstance(parsed_args, dict):
                            return str(func(**parsed_args))
                        elif isinstance(parsed_args, list):
                            return str(func(*parsed_args))
                except Exception:
                    pass

                # Fallback as raw string argument
                try:
                    if (args_str.startswith('"') and args_str.endswith('"')) or (args_str.startswith("'") and args_str.endswith("'")):
                        args_str = args_str[1:-1]
                    return str(func(args_str))
                except Exception as e:
                    return f"Error executing tool {tool_name} with arg '{args_str}': {e}"

        return f"Tool {tool_name} not found."

