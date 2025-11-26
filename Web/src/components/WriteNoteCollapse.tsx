import React, { useRef, useEffect } from 'react';
import Quill from 'quill';
import 'quill/dist/quill.snow.css';
import '../assets/quill-custom.css';

interface WriteNoteCollapseProps {
  onSave?: (title: string, content: string) => void;
}

const WriteNoteCollapse: React.FC<WriteNoteCollapseProps> = ({ onSave }) => {
  const quillRef = useRef<HTMLDivElement>(null);
  const quillInstance = useRef<Quill | null>(null);

  useEffect(() => {
    if (quillRef.current && !quillInstance.current) {
      const enforcingRef = { current: false } as { current: boolean };
      // Custom image handler with camera support
      const imageHandler = () => {
        const input = document.createElement('input');
        input.setAttribute('type', 'file');
        input.setAttribute('accept', 'image/*');
        input.setAttribute('capture', 'environment');
        
        input.onchange = () => {
          const file = input.files?.[0];
          if (file) {
            const reader = new FileReader();
            reader.onload = (e) => {
              const range = quillInstance.current?.getSelection(true);
              if (range && e.target?.result) {
                quillInstance.current?.insertEmbed(range.index, 'image', e.target.result);
                quillInstance.current?.setSelection(range.index + 1, 0);
              }
            };
            reader.readAsDataURL(file);
          }
        };
        
        input.click();
      };

      quillInstance.current = new Quill(quillRef.current, {
        theme: 'snow',
        placeholder: 'Enter note title...',
        modules: {
          toolbar: {
            container: [
              [{ 'header': [1, 2, 3, 4, 5, 6, false] }],
              ['bold', 'italic', 'underline', 'strike'],
              ['blockquote', 'code-block'],
              [{ 'list': 'ordered'}, { 'list': 'bullet' }],
              [{ 'indent': '-1'}, { 'indent': '+1' }],
              [{ 'direction': 'rtl' }],
              ['link', 'image'],
              ['clean']
            ],
            handlers: {
              image: imageHandler
            }
          }
        }
      });

      // Enforce: only apply header 1 automatically after user types first line; no placeholder injection
      const enforceFirstLineHeader = () => {
        if (!quillInstance.current || enforcingRef.current) return;
        enforcingRef.current = true;
        const editor = quillInstance.current;
        const text = editor.getText();
        if (text.trim() === '') { // Empty: do nothing (let placeholder show)
          enforcingRef.current = false;
          return;
        }
        const firstLineEnd = text.indexOf('\n');
        const headingLength = firstLineEnd === -1 ? text.length : firstLineEnd;
        // Apply header 1 to first line only if not already
        if (headingLength > 0) {
          const currentFormat = editor.getFormat(0, headingLength);
          if (!currentFormat.header || currentFormat.header !== 1) {
            editor.formatLine(0, headingLength, 'header', 1);
          }
        }
        enforcingRef.current = false;
      };

      quillInstance.current.on('text-change', enforceFirstLineHeader);
      quillInstance.current.on('selection-change', enforceFirstLineHeader);
    }

    return () => {
      if (quillInstance.current) {
        quillInstance.current = null;
      }
    };
  }, []);

  const handleSave = () => {
    if (!quillInstance.current) return;

    // Get plain text to derive title (first line)
    const plainText = quillInstance.current.getText();
    const firstLineEnd = plainText.indexOf('\n');
    const title = (firstLineEnd === -1 ? plainText : plainText.slice(0, firstLineEnd)).trim();

    // Get full HTML
    const fullHtml = quillInstance.current.root.innerHTML.trim();

    // Remove first heading tag (h1-h6) that matches the title text to produce content HTML
    let contentHtml = fullHtml;
    const headingRegex = new RegExp(`^<h[1-6][^>]*>\\s*${title.replace(/[-/\\^$*+?.()|[\]{}]/g, r => r.replace(/./g, '\\$&'))}\\s*<\\/h[1-6]>`, 'i');
    if (headingRegex.test(fullHtml)) {
      contentHtml = fullHtml.replace(headingRegex, '').trim();
    }
    // If leftover starts with a <p><br></p> or leading break, clean it
    contentHtml = contentHtml.replace(/^<p><br\/?><\/p>/i, '').trim();

    console.log('Extracted title:', title);
    console.log('Extracted content HTML:', contentHtml);

    if (onSave) {
      onSave(title, contentHtml);
    }
  };

  const handleClose = () => {
    const collapseElement = document.getElementById('collapseMenu');
    if (collapseElement) {
      const bsCollapse = new (window as any).bootstrap.Collapse(collapseElement, {
        toggle: false
      });
      bsCollapse.hide();
    }
  };

  return (
    <div className="collapse" id="collapseMenu">
      <div className="card card-block card-stretch">
        <div className="card-body write-card">
          <div className="container-fluid collapse-fluid">
            <div className="row">
              <div className="col-md-12 col-lg-12 p-0">
                <div className="card card-transparent card-block card-stretch event-note">
                  <div className="card-body px-0 bukmark">
                    <div className="d-flex align-items-center justify-content-between pb-2 mb-3 border-bottom">
                      <div className="quill-tool"></div>
                      <div className="iq-full-screen">
                        <a 
                          href="#" 
                          onClick={(e) => {
                            e.preventDefault();
                            const elem = document.documentElement;
                            if (!document.fullscreenElement) {
                              elem.requestFullscreen();
                            } else {
                              document.exitFullscreen();
                            }
                          }}
                        >
                          <i className="las la-expand-arrows-alt font-size-18"></i>
                        </a>
                      </div>
                    </div>
                    
                    {/* Quill Editor */}
                    <div 
                      ref={quillRef} 
                      style={{ 
                        minHeight: '300px',
                        fontSize: '15px',
                        lineHeight: '1.6',
                        color: '#333'
                      }}
                    ></div>
                  </div>
                </div>

                <div className="col-lg-12 p-0 d-flex justify-content-end mt-3">
                  <button
                    type="button"
                    className="btn btn-outline-primary mr-2"
                    onClick={handleClose}
                  >
                    Close
                  </button>
                  <button
                    type="button"
                    className="btn btn-primary"
                    onClick={handleSave}
                  >
                    Save
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default WriteNoteCollapse;
