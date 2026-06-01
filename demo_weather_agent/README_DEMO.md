# Bài Tập Demo: ReAct Agent Tra Cứu Thời Tiết & Gợi Ý Trang Phục

Chào mừng các học viên đến với bài tập thực hành độc lập! Bài tập này giúp các bạn hiểu rõ **ReAct Loop** hoạt động như thế nào, cách Agent tự phối hợp các công cụ với nhau và tại sao **Vết chạy (Trace) lại quan trọng hơn Câu trả lời cuối cùng (Final Answer)**.

---

## 🎯 Mục tiêu bài học
1. Hiểu sự khác biệt giữa System Prompt yếu (dẫn tới đoán mò kết quả) và System Prompt chuẩn mực.
2. Học cách đọc hiểu dấu vết suy nghĩ (`Thought`), hành động (`Action`) và kết quả công cụ (`Observation`).
3. Nhận ra rằng một câu trả lời trông có vẻ "mượt mà" nhưng không hề gọi Tool thực chất chỉ là một lời nói dối (Hallucination).

---

## 📂 Cấu trúc thư mục độc lập
Thư mục `/demo_weather_agent` gồm các thành phần:
- [tools.py](file:///e:/VinUni_NhanTai_AI_ThucChien/Day-3-Lab-Chatbot-vs-react-agent/demo_weather_agent/tools.py): Định nghĩa 2 công cụ `get_weather` (Lấy thời tiết) và `recommend_outfit` (Gợi ý đồ mặc).
- [agent.py](file:///e:/VinUni_NhanTai_AI_ThucChien/Day-3-Lab-Chatbot-vs-react-agent/demo_weather_agent/agent.py): Chứa vòng lặp ReAct, bộ phân tích cú pháp gọi hàm (AST) và hiển thị vết màu trực quan trên Console.
- [run_demo_fail.py](file:///e:/VinUni_NhanTai_AI_ThucChien/Day-3-Lab-Chatbot-vs-react-agent/demo_weather_agent/run_demo_fail.py): Chạy kịch bản lỗi (Agent tự đoán mò hoặc đi tắt).
- [run_demo_fixed.py](file:///e:/VinUni_NhanTai_AI_ThucChien/Day-3-Lab-Chatbot-vs-react-agent/demo_weather_agent/run_demo_fixed.py): Chạy kịch bản chuẩn mực sau khi sửa prompt/guardrails.

---

## 🚀 Hướng dẫn thực hành cho học viên

### Bước 1: Kích hoạt môi trường và chạy thử phiên bản LỖI (Fail)
Mở terminal tại thư mục dự án và chạy lệnh sau:
```bash
python demo_weather_agent/run_demo_fail.py
```

#### 🔍 Những điều cần quan sát ở Trace Lỗi:
1. Agent có gọi công cụ `get_weather` để tra cứu thời tiết Hà Nội trước không? 
2. Hay nó tự bịa ra thời tiết (ví dụ: *"Hà Nội mùa này thường nắng ấm..."*) rồi gọi thẳng công cụ gợi ý trang phục với số liệu giả?
3. Hoặc thậm chí nó trả lời thẳng `Final Answer` mà không thèm gọi bất kỳ công cụ nào!
*Lưu ý: Mặc dù câu trả lời cuối cùng đọc lên có vẻ rất hợp lý, nhưng khi nhìn vào vết Trace, bạn sẽ thấy Agent hoàn toàn bỏ qua việc truy vấn thông tin thực tế từ công cụ.*

---

### Bước 2: Chạy phiên bản SỬA LỖI (Fixed)
Chạy lệnh sau trên terminal:
```bash
python demo_weather_agent/run_demo_fixed.py
```

#### 🔍 Những điều cần quan sát ở Trace Đúng:
Quan sát thứ tự tuần tự của Agent:
- **Thought 1**: Nhận thấy cần biết thời tiết Hà Nội -> Gọi `get_weather("Hanoi")`.
- **Observation 1**: Hệ thống trả về `Heavy Rain, Temperature: 18°C`.
- **Thought 2**: Dựa vào thông tin thực tế `18°C` và `Heavy Rain` -> Gọi `recommend_outfit(temperature=18, condition="Heavy Rain")`.
- **Observation 2**: Trả về gợi ý mặc áo ấm và mang theo ô/áo mưa.
- **Thought 3**: Đã có đủ thông tin -> Kết luận `Final Answer` chính xác dựa trên dữ liệu thật.

---

## 💡 Bài học rút ra cho học viên
> "In the world of AI, the trace is the truth."
Một câu trả lời của AI trông có vẻ đúng có thể chỉ là một sự bịa đặt ngẫu nhiên. Chỉ bằng cách phân tích **Thought, Action, và Observation**, chúng ta mới biết chắc chắn hệ thống có đang suy luận logic và sử dụng dữ liệu thực tế hay không. Đây chính là bản chất của việc kiểm thử và xây dựng AI Agent trong môi trường doanh nghiệp.
