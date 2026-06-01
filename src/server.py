import os
import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
import json
import urllib.parse
from http.server import SimpleHTTPRequestHandler, HTTPServer
from dotenv import load_dotenv

# Add parent directory to system path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.gemini_provider import GeminiProvider
from src.core.openai_provider import OpenAIProvider
from src.agent.agent import ReActAgent
from src.tools.sales_tools import sales_tools_list
from src.telemetry.logger import logger

load_dotenv(override=True)

class CellphoneSServer(SimpleHTTPRequestHandler):
    def end_headers(self):
        # Allow CORS
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200, "ok")
        self.end_headers()

    def do_GET(self):
        # Serve index.html when root is requested
        if self.path == '/' or self.path == '/index.html':
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            
            # Read index.html from src/index.html
            html_path = os.path.join(os.path.dirname(__file__), 'index.html')
            if os.path.exists(html_path):
                with open(html_path, 'r', encoding='utf-8') as f:
                    self.wfile.write(f.read().encode('utf-8'))
            else:
                self.wfile.write("<h1>index.html not found!</h1>".encode('utf-8'))
            return
            
        return super().do_GET()

    def do_POST(self):
        if self.path == '/api/chat':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            user_message = data.get('message', '')
            provider_type = data.get('provider', 'google')  # google | openai | local
            
            # Setup logger trace buffer
            logger.trace_buffer = []
            
            try:
                # Initialize LLM Provider
                provider = self.initialize_provider(provider_type)
                
                # Initialize ReAct Agent
                agent = ReActAgent(llm=provider, tools=sales_tools_list, max_steps=6)
                
                # Run Agent
                final_answer = agent.run(user_message)
                
                # Retrieve buffered traces
                traces = logger.trace_buffer
                logger.trace_buffer = None  # Reset buffer
                
                # Prepare JSON response
                response_data = {
                    "status": "success",
                    "answer": final_answer,
                    "traces": traces
                }
                
            except Exception as e:
                response_data = {
                    "status": "error",
                    "message": str(e),
                    "traces": logger.trace_buffer or []
                }
                logger.trace_buffer = None
                
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.end_headers()
            self.wfile.write(json.dumps(response_data, ensure_ascii=False).encode('utf-8'))
            return
            
        elif self.path == '/api/check_local':
            import requests
            ollama_status = False
            lm_studio_status = False
            
            # Check Ollama
            try:
                r = requests.get("http://localhost:11434/api/tags", timeout=1)
                if r.status_code == 200:
                    ollama_status = True
            except Exception:
                pass
                
            # Check LM Studio
            try:
                r = requests.get("http://localhost:1234/v1/models", timeout=1)
                if r.status_code == 200:
                    lm_studio_status = True
            except Exception:
                pass
                
            response_data = {
                "ollama": ollama_status,
                "lm_studio": lm_studio_status,
                "status": "available" if (ollama_status or lm_studio_status) else "offline"
            }
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.end_headers()
            self.wfile.write(json.dumps(response_data, ensure_ascii=False).encode('utf-8'))
            return

    def initialize_provider(self, provider_type: str):
        if provider_type == 'google':
            api_key = os.getenv("GEMINI_API_KEY")
            model_name = os.getenv("DEFAULT_MODEL", "gemini-2.5-flash")
            if not api_key:
                raise ValueError("Không tìm thấy GEMINI_API_KEY trong .env")
            return GeminiProvider(model_name=model_name, api_key=api_key)
            
        elif provider_type == 'openai':
            api_key = os.getenv("OPENAI_API_KEY")
            model_name = os.getenv("OPENAI_MODEL", "gpt-4o")
            if not api_key:
                raise ValueError("Không tìm thấy OPENAI_API_KEY trong .env")
            return OpenAIProvider(model_name=model_name, api_key=api_key)
            
        elif provider_type == 'local':
            # 1. Try real Local GGUF via llama-cpp-python
            local_model_path = r"E:\VinUni_NhanTai_AI_ThucChien\Phi-3-mini-4k-instruct-q4.gguf"
            if os.path.exists(local_model_path):
                try:
                    from src.core.local_provider import LocalProvider
                    print(f"Loading local GGUF model from {local_model_path}...")
                    return LocalProvider(model_path=local_model_path, n_ctx=2048)
                except Exception as e:
                    print(f"Error loading real local GGUF model: {e}. Falling back to API check...")

            # 2. Check if actual local servers are running
            import requests
            
            # 1. Try Ollama
            try:
                r = requests.get("http://localhost:11434/api/tags", timeout=1)
                if r.status_code == 200:
                    # Return OpenAI compatible provider pointing to local Ollama
                    return OpenAIProvider(model_name="phi3", api_key="ollama", base_url="http://localhost:11434/v1")
            except Exception:
                pass
                
            # 2. Try LM Studio
            try:
                r = requests.get("http://localhost:1234/v1/models", timeout=1)
                if r.status_code == 200:
                    return OpenAIProvider(model_name="local-model", api_key="lm-studio", base_url="http://localhost:1234/v1")
            except Exception:
                pass

                     # 3. Fallback: Mock Local Provider to allow testing offline
            from src.core.llm_provider import LLMProvider
            class MockLocalProvider(LLMProvider):
                def generate(self, prompt, system_prompt=None):
                    import re
                    from src.tools.cellphones_db import PHONES_DB
                    from src.tools.sales_tools import check_phone_specs, compare_phones, check_discount, search_phones
                    
                    # Extract the query from prompt
                    match = re.search(r"User Input:\s*(.*?)(?:\n\nScratchpad:|$)", prompt, re.DOTALL)
                    if match:
                        user_query = match.group(1).strip()
                    else:
                        user_query = prompt.strip()
                        
                    q_lower = user_query.lower()
                    
                    # 1. Out-of-scope check (weather, general, personal)
                    out_of_scope_keywords = ["thời tiết", "weather", "nhiệt độ", "ngu", "thông minh", "tuấn", "tài", "ai là", "bản đồ", "địa lý", "thủ đô", "mấy giờ"]
                    if any(kw in q_lower for kw in out_of_scope_keywords):
                        content = (
                            "Thought: Câu hỏi của khách hàng nằm ngoài phạm vi tư vấn điện thoại và khuyến mãi tại CellphoneS. Tôi cần phản hồi lịch sự trực tiếp.\n"
                            "Final Answer: Dạ, em xin lỗi. Em là trợ lý tư vấn sản phẩm thông minh của CellphoneS. Em chỉ có thể hỗ trợ giải đáp các thông tin về thông số kỹ thuật, so sánh, báo giá và khuyến mãi của điện thoại di động thôi ạ. Anh/chị vui lòng hỏi các câu hỏi liên quan đến sản phẩm để em hỗ trợ nhé!"
                        )
                        return {
                            "content": content,
                            "usage": {"prompt_tokens": 200, "completion_tokens": 120, "total_tokens": 320},
                            "latency_ms": 320,
                            "provider": "local-phi3-mock"
                        }
                        
                    # Helper function to extract device names from query
                    def extract_devices(query_str):
                        all_candidates = list(PHONES_DB.keys()) + ["iphone 18", "galaxy j7", "xiaomi t17"]
                        found = []
                        # Sort by length descending to match larger names first
                        for candidate in sorted(all_candidates, key=len, reverse=True):
                            short_name = candidate.replace("samsung galaxy ", "").replace("xiaomi redmi ", "").replace("xiaomi ", "").replace("oppo ", "").replace("realme ", "").replace("vivo ", "")
                            
                            pattern_full = r'\b' + re.escape(candidate) + r'\b'
                            pattern_short = r'\b' + re.escape(short_name) + r'\b'
                            
                            if re.search(pattern_full, query_str) or re.search(pattern_short, query_str) or candidate in query_str or short_name in query_str:
                                if not any(candidate in existing or short_name in existing for existing in found):
                                    found.append(candidate)
                        return found
                        
                    devices = extract_devices(q_lower)
                    
                    # 2. Comparison Check (if 2 devices are found, or query contains compare keywords with at least 1 device)
                    compare_keywords = ["so sánh", "phân vân giữa", "vs", "khác gì"]
                    is_compare_intent = any(kw in q_lower for kw in compare_keywords)
                    
                    if len(devices) >= 2 or (is_compare_intent and len(devices) >= 1):
                        p1 = devices[0]
                        p2 = devices[1] if len(devices) >= 2 else "galaxy j7"
                        
                        obs_str = compare_phones(phone_1=p1, phone_2=p2)
                        obs = json.loads(obs_str)
                        
                        if obs["status"] == "success":
                            p1_info = obs["phone_1"]
                            p2_info = obs["phone_2"]
                            content = (
                                f"Thought: Khách hàng muốn so sánh {p1_info['name']} và {p2_info['name']}. Tôi sẽ gọi compare_phones.\n"
                                f"Action: compare_phones(phone_1='{p1}', phone_2='{p2}')\n"
                                f"Observation: {obs_str}\n"
                                f"Thought: So sánh thành công. Tôi sẽ báo thông số màn hình, CPU, camera, pin và giá bán cho khách.\n"
                                f"Final Answer: [Mô phỏng Phi-3 Cục bộ] Dạ, gửi anh/chị so sánh chi tiết giữa **{p1_info['name']}** và **{p2_info['name']}** tại CellphoneS ạ:\n\n"
                                f"1. **{p1_info['name']}**\n"
                                f"   - **Giá bán**: {p1_info['price']}\n"
                                f"   - **Màn hình**: {p1_info['specs']['screen']}\n"
                                f"   - **CPU**: {p1_info['specs']['cpu']}\n"
                                f"   - **Camera**: {p1_info['specs']['camera']}\n"
                                f"   - **Pin & Sạc**: {p1_info['specs']['battery']}\n\n"
                                f"2. **{p2_info['name']}**\n"
                                f"   - **Giá bán**: {p2_info['price']}\n"
                                f"   - **Màn hình**: {p2_info['specs']['screen']}\n"
                                f"   - **CPU**: {p2_info['specs']['cpu']}\n"
                                f"   - **Camera**: {p2_info['specs']['camera']}\n"
                                f"   - **Pin & Sạc**: {p2_info['specs']['battery']}\n\n"
                                f"Dòng {p1_info['name']} có ưu thế về giá và cấu hình phù hợp với nhu cầu cụ thể của anh/chị. Anh/chị muốn đặt mua dòng sản phẩm nào ạ?"
                            )
                        else:
                            missing_phones = []
                            from src.tools.sales_tools import fuzzy_find_phone
                            if not fuzzy_find_phone(p1): missing_phones.append(p1)
                            if not fuzzy_find_phone(p2): missing_phones.append(p2)
                            content = (
                                f"Thought: Khách hàng muốn so sánh '{p1}' và '{p2}'. Tôi sẽ gọi compare_phones.\n"
                                f"Action: compare_phones(phone_1='{p1}', phone_2='{p2}')\n"
                                f"Observation: {obs_str}\n"
                                f"Thought: Không tìm thấy sản phẩm. Tôi phải thông báo chính xác cho khách hàng là thiết bị không có thật hoặc không kinh doanh tại hệ thống để tránh ảo giác.\n"
                                f"Final Answer: [Mô phỏng Phi-3 Cục bộ] Dạ, CellphoneS xin lỗi. Em không thể so sánh vì không tìm thấy sản phẩm '{', '.join(missing_phones)}' trong cơ sở dữ liệu. Hiện dòng máy mới nhất đang kinh doanh là iPhone 17 series và Samsung Galaxy S26 Ultra. Anh/chị vui lòng kiểm tra lại tên sản phẩm chính xác nhé ạ!"
                            )
                        return {
                            "content": content,
                            "usage": {"prompt_tokens": 280, "completion_tokens": 300, "total_tokens": 580},
                            "latency_ms": 520,
                            "provider": "local-phi3-mock"
                        }
                    
                    # 3. Specs/Price Check for a single device
                    elif len(devices) == 1:
                        matched_model = devices[0]
                        obs_str = check_phone_specs(phone_name=matched_model)
                        obs = json.loads(obs_str)
                        
                        if obs["status"] == "success":
                            content = (
                                f"Thought: Khách hàng hỏi thông tin specs/giá của '{matched_model}'. Tôi sẽ gọi check_phone_specs.\n"
                                f"Action: check_phone_specs(phone_name='{matched_model}')\n"
                                f"Observation: {obs_str}\n"
                                f"Thought: Tra cứu thành công. Tôi sẽ báo cấu hình chi tiết, giá gốc, giá khuyến mãi, màu sắc và tình trạng tồn kho.\n"
                                f"Final Answer: [Mô phỏng Phi-3 Cục bộ] Dạ, mẫu máy **{obs['name']}** tại CellphoneS đang có cấu hình và giá bán cực kỳ tốt như sau ạ:\n\n"
                                f"- **Giá khuyến mãi**: {obs['price']} (Giá gốc: {obs['original_price']})\n"
                                f"- **Màn hình**: {obs['specs']['screen']}\n"
                                f"- **CPU**: {obs['specs']['cpu']}\n"
                                f"- **Camera**: {obs['specs']['camera']}\n"
                                f"- **Pin & Sạc**: {obs['specs']['battery']}\n"
                                f"- **Màu sắc**: {obs['colors']}\n"
                                f"- **Tồn kho**: {obs['stock']}\n\n"
                                f"Máy đang sẵn hàng và hỗ trợ nhiều khuyến mãi. Anh/chị có muốn em đặt giữ hàng giúp mình không ạ?"
                            )
                        else:
                            content = (
                                f"Thought: Khách hàng hỏi thông tin sản phẩm '{matched_model}'. Tôi sẽ gọi check_phone_specs.\n"
                                f"Action: check_phone_specs(phone_name='{matched_model}')\n"
                                f"Observation: {obs_str}\n"
                                f"Thought: Không tìm thấy sản phẩm. Tôi sẽ thông báo chính xác cho khách hàng là CellphoneS hiện không kinh doanh sản phẩm này để tránh ảo giác.\n"
                                f"Final Answer: [Mô phỏng Phi-3 Cục bộ] Dạ, rất tiếc. Sản phẩm '{matched_model}' hiện không có trong danh mục sản phẩm của CellphoneS và có thể là dòng sản phẩm không có thật hoặc đã ngừng kinh doanh. Anh/chị có thể tham khảo dòng máy khác như Xiaomi 14 Ultra hoặc iPhone 17 series mới nhất nhé ạ!"
                            )
                        return {
                            "content": content,
                            "usage": {"prompt_tokens": 240, "completion_tokens": 220, "total_tokens": 460},
                            "latency_ms": 400,
                            "provider": "local-phi3-mock"
                        }
                    
                    # 4. Price Range filter check (dưới X triệu, từ Y đến Z triệu)
                    under_match = re.search(r"(dưới|thấp hơn|nhỏ hơn|tối đa)\s*(\d+)\s*(triệu|tr|t)", q_lower)
                    between_match = re.search(r"(khoảng|từ|trong khoảng)\s*(\d+)\s*(?:đến|-|và)\s*(\d+)\s*(triệu|tr|t)", q_lower)
                    
                    if under_match:
                        val = int(under_match.group(2)) * 1000000
                        obs_str = search_phones(max_price=val)
                        obs = json.loads(obs_str)
                        
                        if obs["status"] == "success":
                            phone_list_str = "\n".join([f"- **{p['name']}**: Giá {p['price']} (Màn hình: {p['specs']['screen']}, CPU: {p['specs']['cpu']})" for p in obs["phones"]])
                            content = (
                                f"Thought: Khách hàng muốn tìm điện thoại dưới {under_match.group(2)} triệu. Tôi sẽ sử dụng công cụ search_phones với tham số max_price={val}.\n"
                                f"Action: search_phones(max_price={val})\n"
                                f"Observation: {obs_str}\n"
                                f"Thought: Đã tìm thấy danh sách máy phù hợp. Tôi sẽ liệt kê chi tiết cấu hình và giá cho khách hàng.\n"
                                f"Final Answer: [Mô phỏng Phi-3 Cục bộ] Dạ, hiện tại CellphoneS đang có sẵn các sản phẩm dưới {under_match.group(2)} triệu đồng rất phù hợp với nhu cầu của anh/chị như sau ạ:\n\n"
                                f"{phone_list_str}\n\nAnh/chị có muốn tìm hiểu kỹ hơn về mẫu máy nào trong danh sách trên không ạ?"
                            )
                        else:
                            content = (
                                f"Thought: Khách hàng muốn tìm điện thoại dưới {under_match.group(2)} triệu. Tôi sẽ gọi search_phones.\n"
                                f"Action: search_phones(max_price={val})\n"
                                f"Observation: {obs_str}\n"
                                f"Thought: Không tìm thấy mẫu máy nào. Tôi sẽ thông báo cho khách hàng.\n"
                                f"Final Answer: [Mô phỏng Phi-3 Cục bộ] Dạ, hiện tại CellphoneS chưa có sẵn mẫu điện thoại nào có mức giá dưới {under_match.group(2)} triệu đồng trong kho hàng ạ. Anh/chị có thể tham khảo nâng thêm phân khúc giá để em tìm kiếm thêm nhé!"
                            )
                        return {
                            "content": content,
                            "usage": {"prompt_tokens": 250, "completion_tokens": 240, "total_tokens": 490},
                            "latency_ms": 450,
                            "provider": "local-phi3-mock"
                        }
                        
                    elif between_match:
                        val_min = int(between_match.group(2)) * 1000000
                        val_max = int(between_match.group(3)) * 1000000
                        obs_str = search_phones(min_price=val_min, max_price=val_max)
                        obs = json.loads(obs_str)
                        
                        if obs["status"] == "success":
                            phone_list_str = "\n".join([f"- **{p['name']}**: Giá {p['price']} ({p['specs']['screen']})" for p in obs["phones"]])
                            content = (
                                f"Thought: Khách hàng muốn tìm máy trong khoảng {between_match.group(2)}-{between_match.group(3)} triệu. Tôi sẽ gọi search_phones.\n"
                                f"Action: search_phones(min_price={val_min}, max_price={val_max})\n"
                                f"Observation: {obs_str}\n"
                                f"Thought: Đã tìm thấy máy phù hợp. Tôi sẽ phản hồi kèm chi tiết sản phẩm.\n"
                                f"Final Answer: [Mô phỏng Phi-3 Cục bộ] Dạ, trong phân khúc từ {between_match.group(2)} đến {between_match.group(3)} triệu đồng, CellphoneS xin gợi ý các dòng điện thoại sau ạ:\n\n"
                                f"{phone_list_str}\n\nAnh/chị ấn tượng với sản phẩm nào nhất để em tư vấn chi tiết hơn ạ?"
                            )
                        else:
                            content = (
                                f"Thought: Khách hàng muốn tìm máy trong khoảng giá {between_match.group(2)}-{between_match.group(3)} triệu. Gọi search_phones.\n"
                                f"Action: search_phones(min_price={val_min}, max_price={val_max})\n"
                                f"Observation: {obs_str}\n"
                                f"Thought: Không tìm thấy máy phù hợp.\n"
                                f"Final Answer: [Mô phỏng Phi-3 Cục bộ] Dạ, hiện CellphoneS chưa có mẫu máy nào nằm trong khoảng giá từ {between_match.group(2)} đến {between_match.group(3)} triệu đồng ạ. Anh/chị có thể tham khảo khoảng giá rộng hơn được không ạ?"
                            )
                        return {
                            "content": content,
                            "usage": {"prompt_tokens": 260, "completion_tokens": 230, "total_tokens": 490},
                            "latency_ms": 480,
                            "provider": "local-phi3-mock"
                        }
                    
                    # 5. Discount Check
                    discount_keywords = ["khuyến mãi", "giảm giá", "coupon", "ưu đãi", "quà tặng"]
                    if any(kw in q_lower for kw in discount_keywords):
                        brands = ["apple", "samsung", "xiaomi", "oppo", "vivo", "realme"]
                        matched_brand = "samsung"
                        for b in brands:
                            if b in q_lower or (b == "apple" and "iphone" in q_lower):
                                matched_brand = b
                                break
                                
                        obs_str = check_discount(brand=matched_brand)
                        obs = json.loads(obs_str)
                        
                        content = (
                            f"Thought: Khách hàng muốn tìm ưu đãi của hãng '{matched_brand}'. Tôi sẽ gọi check_discount.\n"
                            f"Action: check_discount(brand='{matched_brand}')\n"
                            f"Observation: {obs_str}\n"
                            f"Thought: Đã lấy được thông tin khuyến mãi. Tôi sẽ phản hồi đầy đủ cho khách.\n"
                            f"Final Answer: [Mô phỏng Phi-3 Cục bộ] Dạ, hiện tại chương trình khuyến mãi đặc quyền cho các sản phẩm hãng **{matched_brand.capitalize()}** tại CellphoneS đang diễn ra rất hấp dẫn ạ:\n"
                            f"> {obs['discount_info']}\n\nAnh/chị có muốn chọn mua mẫu máy nào của {matched_brand.capitalize()} để áp dụng ưu đãi này không ạ?"
                        )
                        return {
                            "content": content,
                            "usage": {"prompt_tokens": 220, "completion_tokens": 150, "total_tokens": 370},
                            "latency_ms": 380,
                            "provider": "local-phi3-mock"
                        }
                        
                    # 6. Default Welcome Response
                    content = (
                        "Final Answer: [Mô phỏng Phi-3 Cục bộ] Dạ, CellphoneS AI Agent xin chào! Em là trợ lý tư vấn sản phẩm thông minh. "
                        "Em có thể giúp gì cho anh/chị về các dòng điện thoại iPhone, Samsung, Xiaomi đang hot hiện nay, hoặc hỗ trợ so sánh sản phẩm, tra cứu thông số và khuyến mãi ạ?"
                    )
                    return {
                        "content": content,
                        "usage": {"prompt_tokens": 100, "completion_tokens": 60, "total_tokens": 160},
                        "latency_ms": 200,
                        "provider": "local-phi3-mock"
                    }
                
                def stream(self, prompt, system_prompt=None):
                    res = self.generate(prompt, system_prompt)
                    yield res["content"]
            return MockLocalProvider(model_name="phi-3-mini-mock")

def run(port=8000):
    # Ensure current working directory is workspace root
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    server_address = ('', port)
    httpd = HTTPServer(server_address, CellphoneSServer)
    print(f"[SERVER] CellphoneS Agent Server running on http://localhost:{port}...")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
        httpd.server_close()

if __name__ == '__main__':
    run()
