-- Trigger 1: Tự động làm sạch content và xử lý ảnh
CREATE OR REPLACE FUNCTION process_note_content()
RETURNS TRIGGER AS $$
BEGIN
    -- Làm sạch HTML content để lấy text thuần
    IF NEW.content IS NOT NULL THEN
        NEW.clean_text_content := regexp_replace(NEW.content, '<[^>]*>', '', 'g');
    END IF;
    
    -- Xác định note_type
    IF NEW.image_filename IS NOT NULL THEN
        IF NEW.clean_text_content IS NOT NULL AND length(trim(NEW.clean_text_content)) > 0 THEN
            NEW.note_type := 'mixed';
        ELSE
            NEW.note_type := 'image';
        END IF;
    ELSE
        NEW.note_type := 'text';
    END IF;
    
    -- Reset extraction status nếu content thay đổi
    IF OLD.content IS DISTINCT FROM NEW.content OR 
       OLD.image_filename IS DISTINCT FROM NEW.image_filename THEN
        NEW.extraction_status := 'pending';
        NEW.embedding := NULL;
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_process_content
    BEFORE INSERT OR UPDATE ON notes
    FOR EACH ROW
    EXECUTE FUNCTION process_note_content();

-- Trigger 2: Tự động tạo events từ extracted_data
CREATE OR REPLACE FUNCTION create_events_from_extraction()
RETURNS TRIGGER AS $$
DECLARE
    event_time TIMESTAMPTZ;
    date_str TEXT;
    time_str TEXT;
BEGIN
    IF NEW.extraction_status = 'completed' AND NEW.extracted_data IS NOT NULL THEN
        -- Xóa events cũ
        DELETE FROM note_events WHERE note_id = NEW.id;
        
        -- Tạo events từ dates và times
        IF NEW.extracted_data ? 'entities' THEN
            -- Xử lý dates
            IF NEW.extracted_data->'entities' ? 'dates' THEN
                FOR i IN 0..jsonb_array_length(NEW.extracted_data->'entities'->'dates') - 1 LOOP
                    date_str := NEW.extracted_data->'entities'->'dates'->>i;
                    CONTINUE WHEN date_str IS NULL;
                    
                    -- Kết hợp với time nếu có
                    IF NEW.extracted_data->'entities' ? 'times' AND 
                       jsonb_array_length(NEW.extracted_data->'entities'->'times') > 0 THEN
                        time_str := NEW.extracted_data->'entities'->'times'->>0;
                        event_time := (date_str || ' ' || COALESCE(time_str, '09:00'))::TIMESTAMPTZ;
                    ELSE
                        event_time := (date_str || ' 09:00')::TIMESTAMPTZ;
                    END IF;
                    
                    -- Tạo reminder (30 phút trước) và deadline
                    IF event_time > NOW() THEN
                        INSERT INTO note_events (note_id, event_type, event_utc) VALUES
                        (NEW.id, 'reminder', event_time - INTERVAL '30 minutes'),
                        (NEW.id, 'deadline', event_time);
                    END IF;
                END LOOP;
            END IF;
        END IF;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_auto_events
    AFTER UPDATE ON notes
    FOR EACH ROW
    WHEN (NEW.extraction_status = 'completed' AND NEW.extracted_data IS NOT NULL)
    EXECUTE FUNCTION create_events_from_extraction();

-- Trigger 3: Tự động tạo financial records
CREATE OR REPLACE FUNCTION create_finance_records()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.extraction_status = 'completed' AND 
       NEW.extracted_data IS NOT NULL AND
       NEW.extracted_data->'entities' ? 'amounts' THEN
        
        DELETE FROM note_finance WHERE note_id = NEW.id;
        
        INSERT INTO note_finance (note_id, amount, currency, category, is_income, transaction_date)
        SELECT 
            NEW.id,
            (elem->>'value')::DECIMAL,
            COALESCE(elem->>'currency', 'VND'),
            COALESCE(
                (SELECT category 
                 FROM jsonb_array_elements_text(
                     COALESCE(NEW.extracted_data->'categories', '[]'::JSONB)
                 ) AS category 
                 LIMIT 1),
                'other'
            ),
            COALESCE((elem->>'type') = 'income', false),
            COALESCE(
                (NEW.extracted_data->'entities'->'dates'->>0)::DATE,
                NEW.created_utc::DATE
            )
        FROM jsonb_array_elements(NEW.extracted_data->'entities'->'amounts') AS elem
        WHERE elem->>'value' IS NOT NULL;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_auto_finance
    AFTER UPDATE ON notes
    FOR EACH ROW
    WHEN (NEW.extraction_status = 'completed')
    EXECUTE FUNCTION create_finance_records();