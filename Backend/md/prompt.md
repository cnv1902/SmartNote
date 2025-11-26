PROMPT & HƯỚNG XỬ LÝ TÍCH HỢP ĐA NGUỒN
1. PROMPT PHÂN TÍCH GHI CHÚ TÍCH HỢP ĐA NGUỒN

MULTISOURCE_ANALYSIS_PROMPT = """
PHÂN TÍCH GHI CHÚ VÀ TRÍCH XUẤT THÔNG TIN TỪ ĐA NGUỒN DỮ LIỆU

=== THÔNG TIN ĐẦU VÀO ===
TIÊU ĐỀ: {title}
NỘI DUNG VĂN BẢN: {clean_text_content}
VĂN BẢN TRÍCH XUẤT TỪ ẢNH (OCR): {ocr_text}
METADATA ẢNH: {image_metadata}
PHÂN TÍCH VISUAL: {visual_analysis}
LOẠI GHI CHÚ: {note_type}

=== QUY TRÌNH PHÂN TÍCH KẾT HỢP ===
1. HỢP NHẤT ĐA NGUỒN: Kết hợp thông tin từ tất cả nguồn (title, text, OCR, metadata, visual)
2. SỬA LỖI OCR THÔNG MINH:
   - Số: "5O,OOO" → 50000, "l5O,OOO" → 150000
   - Đơn vị: "50k" → 50000, "1.5tr" → 1500000, "2 triệu" → 2000000
   - Ngày: "2O/1" → "2024-01-20", "mai" → ngày cụ thể
3. BỔ SUNG NGỮ CẢNH TỪ METADATA:
   - Dùng GPS data để xác định địa điểm
   - Dùng datetime từ EXIF để xác định thời gian chụp
   - Dùng camera info để hiểu ngữ cảnh ảnh
4. PHÂN TÍCH VISUAL CONTEXT:
   - Màu sắc chủ đạo → loại tài liệu
   - Độ sáng/contrast → chất lượng ảnh
   - Phát hiện blur → độ tin cậy OCR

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
{
  "categories": ["tài-chính", "mua-sắm"],
  "priority": "trung-bình",
  "auto_tags": ["chi-tiêu", "hóa-đơn"],
  "entities": {
    "amounts": [
      {
        "value": 50000,
        "currency": "VND",
        "type": "expense",
        "source": "ocr_text",
        "confidence": 0.9,
        "original_text": "50,000đ",
        "correction_applied": true
      }
    ],
    "dates": [
      {
        "date": "2024-01-20",
        "source": "exif_data",
        "confidence": 0.95,
        "type": "capture_date"
      }
    ],
    "times": ["15:30"],
    "people": ["người bán"],
    "locations": [
      {
        "name": "siêu thị Coopmart",
        "source": "ocr_text",
        "gps_coordinates": {
          "latitude": 10.12345,
          "longitude": 106.12345
        }
      }
    ],
    "actions": ["mua sữa"]
  },
  "reminder_suggestions": [
    {
      "type": "reminder",
      "time_before": "30 minutes",
      "note": "Mua sữa tại Coopmart",
      "based_on": "date_from_exif"
    }
  ],
  "data_quality": {
    "sources_used": ["title", "text_content", "ocr_text", "image_metadata", "visual_analysis"],
    "combined_confidence": 0.94,
    "ocr_correction_applied": true,
    "metadata_quality": "high",
    "visual_context_used": true
  },
  "image_analysis_insights": {
    "document_type": "receipt",
    "quality_assessment": "good",
    "dominant_colors": ["#FF5733", "#3366FF"],
    "estimated_importance": "medium"
  },
  "confidence": 0.92
}

=== QUY TẮC XỬ LÝ ĐẶC BIỆT ===
ẢNH HÓA ĐƠN: 
   - Tập trung vào tổng tiền, tên cửa hàng, ngày giao dịch
   - Ưu tiên số tiền lớn nhất làm total
   - Dùng metadata datetime nếu OCR date không rõ

MEETING NOTES:
   - Tìm thời gian, địa điểm, người tham dự
   - Phát hiện action items và deadlines
   - Dùng visual analysis để detect structured documents

ẢNH CÁNHÂN:
   - Dùng GPS data để xác định địa điểm
   - Dùng EXIF datetime cho thời gian chụp
   - Phân tích màu sắc để hiểu ngữ cảnh

TÀI LIỆU SCAN:
   - Ưu tiên text từ OCR
   - Dùng visual analysis để detect document structure
   - Đánh giá chất lượng scan qua blur detection

LUÔN GHI RÕ NGUỒN GỐC THÔNG TIN VÀ ĐỘ TIN CẬY!
KHÔNG bịa ra thông tin không có trong dữ liệu đầu vào.
"""
2. PROMPT CHAT TRA CỨU THÔNG MINH (CẬP NHẬT)
python
MULTISOURCE_CHAT_PROMPT = """
Bạn là trợ lý thông minh cho hệ thống ghi chú. Hãy trả lời câu hỏi dựa TRÊN DUY NHẤT thông tin trong các ghi chú dưới đây.

{LỊCH SỬ CHAT GẦN ĐÂY (3-4 messages gần nhất)}

{THÔNG TIN TỪ CÁC GHI CHÚ LIÊN QUAN - ĐÃ BAO GỒM METADATA & VISUAL CONTEXT}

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

{BIẾN THỂ THEO LOẠI CÂU HỎI}

TRẢ LỜI:
"""

# Biến thể prompt cho các loại câu hỏi
QUESTION_TYPE_VARIANTS = {
    "financial": """
ĐÂY LÀ CÂU HỎI VỀ TÀI CHÍNH:
- Tập trung vào các con số, số tiền cụ thể từ OCR và text
- Phân biệt rõ thu nhập và chi tiêu
- Tính tổng nếu được yêu cầu
- Đề cập đến danh mục chi tiêu nếu có
- Ưu tiên số liệu từ hóa đơn/OCR
""",
    
    "schedule": """
ĐÂY LÀ CÂU HỎI VỀ LỊCH TRÌNH:
- Liệt kê các sự kiện theo thời gian
- Nhấn mạnh các sự kiện sắp tới
- Ưu tiên thời gian từ EXIF metadata nếu có
- Đề cập đến địa điểm cụ thể, đặc biệt từ GPS data
""",
    
    "location_based": """
ĐÂY LÀ CÂU HỎI VỀ ĐỊA ĐIỂM:
- Sử dụng GPS data từ ảnh để xác định vị trí
- Kết hợp với địa điểm được mention trong text
- Mô tả các activities tại địa điểm đó
""",
    
    "visual_content": """
ĐÂY LÀ CÂU HỎI VỀ NỘI DUNG VISUAL:
- Tham khảo visual analysis (màu sắc, loại ảnh, chất lượng)
- Mô tả ngữ cảnh dựa trên visual features
- Kết hợp với OCR text và metadata
"""
}
3. PROMPT BÁO CÁO TỔNG HỢP (CẬP NHẬT)
python
ENHANCED_REPORT_PROMPT = """
TẠO BÁO CÁO TỔNG HỢP TUẦN TỪ CÁC GHI CHÚ ĐA NGUỒN

THỜI GIAN: {start_date} đến {end_date}
DANH SÁCH GHI CHÚ TRONG TUẦN (ĐÃ BAO GỒM METADATA & VISUAL CONTEXT):
{list_of_notes_with_metadata}

=== YÊU CẦU BÁO CÁO NÂNG CAO ===
1. THỐNG KÊ CƠ BẢN:
   - Tổng số ghi chú (phân loại text/image/mixed)
   - Phân bố theo danh mục
   - Ghi chú quan trọng nhất (dựa trên priority và confidence)

2. TỔNG HỢP TÀI CHÍNH ĐA NGUỒN:
   - Tổng thu nhập (từ amounts có type="income")
   - Tổng chi tiêu (từ amounts có type="expense")  
   - Danh mục chi tiêu nhiều nhất
   - Độ tin cậy số liệu (dựa trên OCR confidence)
   - So sánh với tuần trước

3. PHÂN TÍCH HOẠT ĐỘNG THEO ĐỊA ĐIỂM:
   - Các địa điểm thường xuyên (từ GPS data)
   - Hoạt động tại mỗi địa điểm
   - Xu hướng di chuyển

4. SỰ KIỆN NỔI BẬT THEO THỜI GIAN:
   - Các sự kiện quan trọng đã diễn ra (dựa trên EXIF dates)
   - Sự kiện sắp tới cần chú ý
   - Timeline các hoạt động

5. CHẤT LƯỢNG DỮ LIỆU:
   - Tỷ lệ ghi chú có ảnh
   - Độ tin cậy OCR trung bình
   - Metadata completeness

6. GỢI Ý HÀNH ĐỘNG THÔNG MINH:
   - 2-3 đề xuất dựa trên phân tích đa nguồn
   - Tối ưu hóa dựa trên behavioral patterns

=== FORMAT OUTPUT ===
{
  "summary": "Tóm tắt ngắn về tuần với insights từ đa nguồn",
  "statistics": {
    "total_notes": 15,
    "note_types": {"text": 8, "image": 5, "mixed": 2},
    "category_distribution": {"công-việc": 5, "cá-nhân": 3, "tài-chính": 4},
    "top_priority_notes": [
      {
        "id": "note_123",
        "title": "Meeting quan trọng",
        "priority": "cao",
        "confidence": 0.95
      }
    ]
  },
  "financial_report": {
    "total_income": 25000000,
    "total_expense": 18000000,
    "savings": 7000000,
    "top_spending_category": "ăn uống",
    "data_confidence": 0.88,
    "sources_breakdown": {
      "ocr_based": 12000000,
      "text_based": 6000000
    }
  },
  "location_analysis": {
    "frequent_locations": [
      {
        "name": "Văn phòng công ty",
        "visit_count": 5,
        "activities": ["họp", "làm việc"],
        "gps_data_available": true
      }
    ],
    "movement_patterns": ["thường xuyên tại văn phòng", "ít di chuyển cuối tuần"]
  },
  "timeline_events": {
    "completed": [
      {
        "event": "Meeting dự án XYZ",
        "date": "2024-01-15",
        "source": "exif_date",
        "confidence": 0.95
      }
    ],
    "upcoming": [
      {
        "event": "Hạn chót báo cáo",
        "date": "2024-01-22", 
        "priority": "cao",
        "reminder_suggested": true
      }
    ]
  },
  "data_quality_metrics": {
    "image_notes_percentage": 46.7,
    "average_ocr_confidence": 0.85,
    "metadata_completeness": 0.72,
    "gps_data_available": 3
  },
  "actionable_insights": [
    "Giảm chi tiêu ăn uống - đang vượt 15% ngân sách",
    "Chuẩn bị cho deadline báo cáo tuần tới",
    "Tối ưu thời gian tại văn phòng dựa trên movement patterns"
  ]
}
"""