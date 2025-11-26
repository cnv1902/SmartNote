"""
Image Processing Service - Extract metadata, OCR, dominant colors
"""
import io
import json
from typing import Dict, Any, Optional, Tuple
from pathlib import Path
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
from colorthief import ColorThief

from app.config import settings


class ImageProcessor:
    """Service xử lý ảnh - metadata, colors, OCR"""
    
    def __init__(self):
        self.ocr_languages = settings.OCR_LANGUAGES
        
        # Cấu hình Tesseract nếu cần
        if settings.TESSERACT_CMD:
            try:
                import pytesseract
                pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_CMD
            except ImportError:
                pass
    
    async def extract_metadata(self, image_path: Path) -> Dict[str, Any]:
        """
        Trích xuất metadata từ ảnh (EXIF, GPS, properties)
        
        Args:
            image_path: Đường dẫn đến file ảnh
            
        Returns:
            Dictionary chứa metadata
        """
        metadata = {
            "format": None,
            "size": None,
            "width": None,
            "height": None,
            "mode": None,
            "exif": {},
            "gps": None,
            "datetime": None,
            "camera": {},
            "dominant_colors": []
        }
        
        try:
            # Mở ảnh với Pillow
            with Image.open(image_path) as img:
                # Basic properties
                metadata["format"] = img.format
                metadata["width"], metadata["height"] = img.size
                metadata["mode"] = img.mode
                metadata["size"] = image_path.stat().st_size
                
                # Extract EXIF
                exif_data = img.getexif()
                if exif_data:
                    exif_dict = self._parse_exif(exif_data)
                    metadata["exif"] = exif_dict
                    
                    # Extract specific fields
                    metadata["datetime"] = exif_dict.get("DateTime")
                    metadata["camera"] = {
                        "make": exif_dict.get("Make"),
                        "model": exif_dict.get("Model"),
                        "software": exif_dict.get("Software")
                    }
                    
                    # Extract GPS
                    gps_data = self._extract_gps(exif_data)
                    if gps_data:
                        metadata["gps"] = gps_data
            
            # Extract dominant colors
            metadata["dominant_colors"] = self._extract_dominant_colors(image_path)
            
        except Exception as e:
            print(f"Lỗi khi extract metadata: {str(e)}")
        
        # Remove None values
        metadata = {k: v for k, v in metadata.items() if v is not None}
        
        return metadata
    
    def _parse_exif(self, exif_data) -> Dict[str, Any]:
        """Parse EXIF data thành dictionary dễ đọc"""
        exif_dict = {}
        
        for tag_id, value in exif_data.items():
            tag_name = TAGS.get(tag_id, tag_id)
            
            # Convert bytes to string
            if isinstance(value, bytes):
                try:
                    value = value.decode('utf-8', errors='ignore')
                except:
                    continue
            
            exif_dict[tag_name] = value
        
        return exif_dict
    
    def _extract_gps(self, exif_data) -> Optional[Dict[str, float]]:
        """
        Trích xuất GPS coordinates từ EXIF
        
        Returns:
            Dictionary với latitude và longitude, hoặc None
        """
        try:
            gps_info = exif_data.get_ifd(0x8825)  # GPS IFD
            if not gps_info:
                return None
            
            gps_data = {}
            for tag_id, value in gps_info.items():
                tag_name = GPSTAGS.get(tag_id, tag_id)
                gps_data[tag_name] = value
            
            # Parse coordinates
            lat = self._convert_to_degrees(gps_data.get("GPSLatitude"))
            lat_ref = gps_data.get("GPSLatitudeRef")
            lon = self._convert_to_degrees(gps_data.get("GPSLongitude"))
            lon_ref = gps_data.get("GPSLongitudeRef")
            
            if lat and lon:
                if lat_ref == "S":
                    lat = -lat
                if lon_ref == "W":
                    lon = -lon
                
                return {
                    "latitude": lat,
                    "longitude": lon,
                    "altitude": gps_data.get("GPSAltitude")
                }
        except Exception as e:
            print(f"Lỗi khi extract GPS: {str(e)}")
        
        return None
    
    def _convert_to_degrees(self, value) -> Optional[float]:
        """Convert GPS coordinates to degrees"""
        if not value:
            return None
        
        try:
            d, m, s = value
            return float(d) + float(m) / 60.0 + float(s) / 3600.0
        except:
            return None
    
    def _extract_dominant_colors(self, image_path: Path, num_colors: int = 3) -> list:
        """
        Trích xuất màu sắc chủ đạo từ ảnh
        
        Args:
            image_path: Đường dẫn ảnh
            num_colors: Số lượng màu cần trích xuất
            
        Returns:
            List các màu hex (["#FF5733", ...])
        """
        try:
            color_thief = ColorThief(str(image_path))
            
            if num_colors == 1:
                dominant_color = color_thief.get_color(quality=1)
                return [self._rgb_to_hex(dominant_color)]
            else:
                palette = color_thief.get_palette(color_count=num_colors, quality=1)
                return [self._rgb_to_hex(color) for color in palette]
        except Exception as e:
            print(f"Lỗi khi extract colors: {str(e)}")
            return []
    
    def _rgb_to_hex(self, rgb: Tuple[int, int, int]) -> str:
        """Convert RGB tuple to hex string"""
        return "#{:02x}{:02x}{:02x}".format(*rgb)
    
    async def perform_ocr(
        self,
        image_path: Path,
        engine: str = "tesseract"
    ) -> Tuple[Optional[str], Optional[float]]:
        """
        Thực hiện OCR trên ảnh
        
        Args:
            image_path: Đường dẫn ảnh
            engine: OCR engine ("tesseract", "cloud_vision")
            
        Returns:
            Tuple (ocr_text, confidence)
        """
        if engine == "tesseract":
            return await self._ocr_tesseract(image_path)
        elif engine == "cloud_vision":
            return await self._ocr_cloud_vision(image_path)
        else:
            raise ValueError(f"OCR engine không hỗ trợ: {engine}")
    
    async def _ocr_tesseract(self, image_path: Path) -> Tuple[Optional[str], Optional[float]]:
        """OCR với Tesseract"""
        try:
            import pytesseract
            from PIL import Image
            
            # Đọc ảnh
            img = Image.open(image_path)
            
            # Perform OCR
            text = pytesseract.image_to_string(
                img,
                lang=self.ocr_languages,
                config='--psm 6'  # Assume uniform block of text
            )
            
            # Get confidence scores
            data = pytesseract.image_to_data(img, lang=self.ocr_languages, output_type=pytesseract.Output.DICT)
            confidences = [int(conf) for conf in data['conf'] if int(conf) > 0]
            avg_confidence = sum(confidences) / len(confidences) / 100 if confidences else 0.0
            
            # Clean text
            text = text.strip()
            
            return (text if text else None, avg_confidence if avg_confidence > 0 else None)
            
        except ImportError:
            print("Tesseract chưa được cài đặt. Bỏ qua OCR.")
            return (None, None)
        except Exception as e:
            print(f"Lỗi khi OCR với Tesseract: {str(e)}")
            return (None, None)
    
    async def _ocr_cloud_vision(self, image_path: Path) -> Tuple[Optional[str], Optional[float]]:
        """
        OCR với Google Cloud Vision API
        TODO: Implement
        """
        raise NotImplementedError("Cloud Vision OCR chưa được implement")
    
    def assess_image_quality(self, metadata: Dict[str, Any]) -> str:
        """
        Đánh giá chất lượng ảnh dựa trên metadata
        
        Args:
            metadata: Image metadata
            
        Returns:
            Quality level: "high", "medium", "low"
        """
        # Simple heuristic based on size
        width = metadata.get("width", 0)
        height = metadata.get("height", 0)
        
        pixels = width * height
        
        if pixels > 2_000_000:  # > 2MP
            return "high"
        elif pixels > 500_000:  # > 0.5MP
            return "medium"
        else:
            return "low"
    
    def detect_document_type(
        self,
        metadata: Dict[str, Any],
        ocr_text: Optional[str]
    ) -> str:
        """
        Phát hiện loại document từ visual features và OCR
        
        Returns:
            Document type: "receipt", "document", "photo", "screenshot", "other"
        """
        # Simple heuristic
        if not ocr_text:
            return "photo"
        
        ocr_lower = ocr_text.lower()
        
        # Receipt detection
        if any(keyword in ocr_lower for keyword in ["tổng", "total", "thanh toán", "payment", "hóa đơn"]):
            return "receipt"
        
        # Document detection
        if len(ocr_text) > 200:
            return "document"
        
        # Screenshot detection (usually has UI elements)
        if any(keyword in ocr_lower for keyword in ["button", "click", "menu", "settings"]):
            return "screenshot"
        
        return "other"


# Singleton instance
image_processor = ImageProcessor()
