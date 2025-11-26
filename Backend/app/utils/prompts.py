"""
LLM Prompts cho các tasks - Load từ prompt.md
"""

MULTISOURCE_ANALYSIS_PROMPT = """
PHÂN TÍCH GHI CHÚ VÀ TRÍCH XUẤT THÔNG TIN TỪ ĐA NGUỒN DỮ LIỆU

=== THÔNG TIN ĐẦU VÀO ===
TIÊU ĐỀ: {title}
NỘI DUNG VĂN BẢN: {clean_text_content}
VĂN BẢN TRÍCH XUẤT TỪ ẢNH (OCR): {ocr_text}
METADATA ẢNH: {image_metadata}
LOẠI GHI CHÚ: {note_type}

=== QUY TRÌNH PHÂN TÍCH KẾT HỢP ===
1. HỢP NHẤT ĐA NGUỒN: Kết hợp thông tin từ tất cả nguồn (title, text, OCR, metadata)
2. SỬA LỖI OCR THÔNG MINH:
   - Số: "5O,OOO" → 50000, "l5O,OOO" → 150000
   - Đơn vị: "50k" → 50000, "1.5tr" → 1500000, "2 triệu" → 2000000
   - Ngày: "2O/1" → "2024-01-20", "mai" → ngày cụ thể
3. BỔ SUNG NGỮ CẢNH TỪ METADATA:
   - Dùng GPS data để xác định địa điểm
   - Dùng datetime từ EXIF để xác định thời gian chụp
4. PHÂN TÍCH VISUAL CONTEXT:
   - Màu sắc chủ đạo → loại tài liệu
   - Độ sáng/contrast → chất lượng ảnh

=== PHÂN LOẠI CÓ SẴN ===
- categories: ["công-việc", "cá-nhân", "học-tập", "tài-chính", "sức-khỏe", "mua-sắm", "ý-tưởng", "ghi-chú-nhanh"]
- priority: ["thấp", "trung-bình", "cao", "khẩn-cấp"]
- auto_tags: ["có-hạn-chót", "cần-theo-dõi", "chi-tiêu", "thu-nhập", "họp", "sự-kiện", "cá-nhân", "quan-trọng", "hóa-đơn", "tài-liệu", "ảnh-cá-nhân"]

=== YÊU CẦU PHÂN TÍCH ===
1. Chọn 1-2 categories phù hợp nhất từ danh sách có sẵn
2. Xác định độ ưu tiên dựa trên mức độ quan trọng và khẩn cấp
3. Gán auto_tags tự động khi phát hiện đặc điểm phù hợp
4. TRÍCH XUẤT THỰC THỂ TỪ TẤT CẢ NGUỒN:
   - Số tiền (chuẩn hóa về VND, ghi rõ nguồn và độ tin cậy)
   - Ngày tháng (chuẩn hóa YYYY-MM-DD, ưu tiên EXIF date nếu có)
   - Giờ giấc (chuẩn hóa HH:MM)
   - Địa điểm (ưu tiên GPS từ metadata)
   - Tên người, hành động cụ thể
5. Đánh giá chất lượng dữ liệu tổng hợp

=== FORMAT OUTPUT JSON ===
{{
  "categories": ["tài-chính", "mua-sắm"],
  "priority": "trung-bình",
  "auto_tags": ["chi-tiêu", "hóa-đơn"],
  "entities": {{
    "amounts": [
      {{
        "value": 50000,
        "currency": "VND",
        "type": "expense",
        "source": "ocr_text",
        "confidence": 0.9,
        "original_text": "50,000đ",
        "correction_applied": true
      }}
    ],
    "dates": [
      {{
        "date": "2024-01-20",
        "source": "exif_data",
        "confidence": 0.95,
        "type": "capture_date"
      }}
    ],
    "times": ["15:30"],
    "people": ["người bán"],
    "locations": [
      {{
        "name": "siêu thị Coopmart",
        "source": "ocr_text",
        "gps_coordinates": {{
          "latitude": 10.12345,
          "longitude": 106.12345
        }}
      }}
    ],
    "actions": ["mua sữa"]
  }},
  "reminder_suggestions": [
    {{
      "type": "reminder",
      "time_before": "30 minutes",
      "note": "Mua sữa tại Coopmart",
      "based_on": "date_from_exif"
    }}
  ],
  "data_quality": {{
    "sources_used": ["title", "text_content", "ocr_text", "image_metadata"],
    "combined_confidence": 0.94,
    "ocr_correction_applied": true,
    "metadata_quality": "high"
  }},
  "image_analysis_insights": {{
    "document_type": "receipt",
    "quality_assessment": "good",
    "dominant_colors": ["#FF5733", "#3366FF"],
    "estimated_importance": "medium"
  }},
  "confidence": 0.92
}}

=== QUY TẮC XỬ LÝ ĐẶC BIỆT ===

1. HÓA ĐƠN / RECEIPT (Phát hiện: có số tiền, tên cửa hàng, ngày):
   - Tập trung vào tổng tiền, tên cửa hàng, ngày giao dịch
    - Ưu tiên số tiền lớn nhất làm total amount
    - Trích xuất từng line item nếu có (tên sản phẩm, số lượng, đơn giá)
    - Format output:
       {{
          "document_type": "receipt",
          "entities": {{
             "amounts": [
                {{"value": 150000, "type": "total", "currency": "VND"}},
                {{"value": 50000, "type": "item", "item_name": "Sữa tươi"}}
             ],
             "merchant": "Siêu thị Coopmart",
             "transaction_date": "2024-01-20",
             "items": [
                {{"name": "Sữa tươi", "quantity": 2, "unit_price": 25000, "total": 50000}}
             ]
          }}
       }}

2. BẢNG BIỂU / TABLE (Phát hiện: có cấu trúc hàng/cột, nhiều con số):
    - Nhận diện header columns và data rows
    - Giữ nguyên cấu trúc bảng khi extract
    - Format output:
       {{
          "document_type": "table",
          "entities": {{
             "table_structure": {{
                "headers": ["Tên", "Số tiền", "Ngày"],
                "rows": [
                   ["Chi phí 1", 50000, "2024-01-20"],
                   ["Chi phí 2", 100000, "2024-01-21"]
                ]
             }},
             "summary": "Bảng chi phí tháng 1/2024"
          }}
       }}

3. LỊCH HỌC / SCHEDULE (Phát hiện: có thời gian, môn học, phòng học):
    - Trích xuất theo format: Thứ/Ngày → Giờ → Môn → Phòng → Giảng viên
    - Nhóm theo tuần hoặc thứ
    - Format output:
       {{
          "document_type": "schedule",
          "entities": {{
             "schedule_items": [
                {{
                   "day": "Thứ 2",
                   "time": "07:30-09:00",
                   "subject": "Toán",
                   "room": "A101",
                   "instructor": "Thầy Nguyễn"
                }}
             ],
             "period": "Tuần 1-16, HK2 2023-2024"
          }}
       }}

4. BIÊN BẢN HỌP / MEETING NOTES:
   - Tìm thời gian, địa điểm, người tham dự
   - Phát hiện action items và deadlines
   - **QUAN TRỌNG**: meeting_date và meeting_time PHẢI có format chuẩn:
     * meeting_date: {{"date": "YYYY-MM-DD", "source": "title/ocr_text/text_content", "confidence": 0.9, "original_text": "tối mai", "assumption": "Giả định ngày hiện tại là YYYY-MM-DD", "correction_applied": true}}
     * meeting_time: {{"time": "HH:MM", "source": "title/ocr_text/text_content", "confidence": 0.95, "original_text": "8h tối"}}
     * meeting_topic: {{"name": "họp BigData", "source": "title", "confidence": 0.9}}
   - Format output:
       {{
          "document_type": "meeting_notes",
          "entities": {{
             "meeting_date": {{"date": "2024-01-20", "source": "title", "confidence": 0.9, "original_text": "tối mai", "assumption": "Ngày hiện tại là 2024-01-19"}},
             "meeting_time": {{"time": "20:00", "source": "title", "confidence": 0.95, "original_text": "8h tối"}},
             "meeting_topic": {{"name": "BigData", "source": "title", "confidence": 0.9}},
             "attendees": [{{"name": "Anh A", "source": "ocr_text", "confidence": 0.8}}],
             "action_items": [
                {{"task": "Hoàn thành báo cáo", "assignee": "Anh A", "deadline": "2024-01-25", "source": "ocr_text", "confidence": 0.85}}
             ]
          }}
       }}

5. ẢNH CÁ NHÂN / PHOTO:
   - Dùng GPS data để xác định địa điểm
   - Dùng EXIF datetime cho thời gian chụp
    - Mô tả nội dung ảnh (người, cảnh vật, hoạt động)
    - Format output:
       {{
          "document_type": "personal_photo",
          "entities": {{
             "location": {{"name": "Công viên Lê Văn Tám", "gps": {{"lat": 10.123, "lon": 106.456}}}},
             "capture_time": "2024-01-20T15:30:00",
             "description": "Ảnh gia đình tại công viên"
          }}
       }}

6. TÀI LIỆU HỌC TẬP / STUDY MATERIAL (Phát hiện: có công thức, định nghĩa):
    - Trích xuất khái niệm chính, công thức quan trọng
    - Giữ nguyên ký hiệu toán học
    - Format output:
       {{
          "document_type": "study_material",
          "entities": {{
             "subject": "Toán",
             "concepts": ["Đạo hàm", "Tích phân"],
             "formulas": ["f'(x) = lim...", "∫f(x)dx = ..."]
          }}
       }}

**QUAN TRỌNG**:
- Tự động phát hiện document_type dựa trên nội dung
- Luôn ghi rõ nguồn gốc thông tin và độ tin cậy
- Giữ nguyên format của document gốc khi có thể
KHÔNG bịa ra thông tin không có trong dữ liệu đầu vào.
"""


MULTISOURCE_CHAT_PROMPT = """
Bạn là trợ lý thông minh cho hệ thống ghi chú. Hãy trả lời câu hỏi dựa TRÊN DUY NHẤT thông tin trong các ghi chú dưới đây.

{chat_history}

{notes_context}

CÂU HỎI HIỆN TẠI: {user_question}

=== HƯỚNG DẪN TRẢ LỜI ĐA NGUỒN ===
1. CHỈ sử dụng thông tin từ các ghi chú được cung cấp
2. KẾT HỢP THÔNG TIN TỪ NHIỀU NGUỒN:
   - Text content từ note
   - OCR text từ ảnh
   - Metadata (GPS, datetime từ ảnh)
   - Visual context (loại ảnh, chất lượng)
3. Nếu không đủ thông tin, trả lời: "Không tìm thấy thông tin phù hợp trong ghi chú của bạn"
4. Trả lời ngắn gọn, tập trung vào câu hỏi
5. Có thể tham chiếu đến nguồn thông tin cụ thể:
   - "Dựa trên ảnh hóa đơn ngày X..."
   - "Theo GPS từ ảnh chụp tại..."
   - "Từ meeting notes ghi ngày..."
6. Với câu hỏi số liệu/tổng hợp, cung cấp con số cụ thể nếu có
7. Giữ tone thân thiện, hữu ích

{question_type_variant}

TRẢ LỜI:
"""


QUESTION_TYPE_VARIANTS = {
    "financial": """
ĐÂY LÀ CÂU HỎI VỀ TÀI CHÍNH:
- Tập trung vào các con số, số tiền cụ thể từ OCR và text
- Phân biệt rõ thu nhập và chi tiêu
- Tính tổng nếu được yêu cầu
- Đề cập đến danh mục chi tiêu nếu có
""",
    
    "schedule": """
ĐÂY LÀ CÂU HỎI VỀ LỊCH TRÌNH:
- Liệt kê các sự kiện theo thời gian
- Nhấn mạnh các sự kiện sắp tới
- Đề cập đến địa điểm cụ thể, đặc biệt từ GPS data
""",
    
    "location_based": """
ĐÂY LÀ CÂU HỎI VỀ ĐỊA ĐIỂM:
- Sử dụng GPS data từ ảnh để xác định vị trí
- Kết hợp với địa điểm được mention trong text
- Mô tả các activities tại địa điểm đó
""",
    
    "general": ""
}


ENHANCED_REPORT_PROMPT = """
TẠO BÁO CÁO TỔNG HỢP TỪ CÁC GHI CHÚ ĐA NGUỒN

THỜI GIAN: {start_date} đến {end_date}
DANH SÁCH GHI CHÚ TRONG TUẦN:
{notes_data}

=== YÊU CẦU BÁO CÁO NÂNG CAO ===
1. THỐNG KÊ CƠ BẢN:
   - Tổng số ghi chú (phân loại text/image/mixed)
   - Phân bố theo danh mục
   - Ghi chú quan trọng nhất

2. TỔNG HỢP TÀI CHÍNH:
   - Tổng thu nhập
   - Tổng chi tiêu
   - Danh mục chi tiêu nhiều nhất
   - Độ tin cậy số liệu

3. PHÂN TÍCH HOẠT ĐỘNG THEO ĐỊA ĐIỂM:
   - Các địa điểm thường xuyên (từ GPS data)
   - Hoạt động tại mỗi địa điểm

4. SỰ KIỆN NỔI BẬT:
   - Các sự kiện đã diễn ra
   - Sự kiện sắp tới

5. CHẤT LƯỢNG DỮ LIỆU:
   - Tỷ lệ ghi chú có ảnh
   - Độ tin cậy OCR trung bình

6. GỢI Ý HÀNH ĐỘNG:
   - 2-3 đề xuất dựa trên phân tích

Trả lời bằng JSON format.
"""
