import React, { useState } from 'react';

interface Tag {
  id: number;
  name: string;
  color: string;
  count: number;
}

const TagSidebar: React.FC = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showRenameModal, setShowRenameModal] = useState(false);
  const [selectedTag, setSelectedTag] = useState<Tag | null>(null);

  const tags: Tag[] = [
    { id: 1, name: 'Design', color: 'primary', count: 10 },
    { id: 2, name: 'Development', color: 'success', count: 8 },
    { id: 3, name: 'Marketing', color: 'danger', count: 5 },
    { id: 4, name: 'Business', color: 'warning', count: 12 },
    { id: 5, name: 'Personal', color: 'info', count: 7 },
    { id: 6, name: 'Travel', color: 'secondary', count: 3 },
    { id: 7, name: 'Food', color: 'dark', count: 9 },
    { id: 8, name: 'Health', color: 'primary', count: 6 },
    { id: 9, name: 'Finance', color: 'success', count: 4 },
    { id: 10, name: 'Education', color: 'danger', count: 11 },
  ];

  const handleRename = (tag: Tag) => {
    setSelectedTag(tag);
    setShowRenameModal(true);
  };

  const handleDelete = (tagId: number) => {
    console.log('Delete tag:', tagId);
  };

  return (
    <>
      <div className={`right-sidebar-mini right-sidebar ${isOpen ? 'open' : ''}`}>
        <div className="right-sidebar-panel p-0">
          <div 
            className="right-sidebar-toggle bg-primary mt-3" 
            onClick={() => setIsOpen(!isOpen)}
          >
            <i className={`ri-${isOpen ? 'close-fill' : 'arrow-left-line'} side-${isOpen ? 'right' : 'left'}-icon`}></i>
          </div>
          
          <div className="card shadow-none tag-details mb-0">
            <div className="card-header d-flex justify-content-between">
              <div className="header-title">
                <h4 className="card-title mb-0">Tag List</h4>
              </div>
              <div>
                <a href="#" onClick={(e) => { e.preventDefault(); setShowCreateModal(true); }}>
                  <i className="ri-add-line font-size-20"></i>
                </a>
              </div>
            </div>
            
            <div className="card-body p-0">
              <ul className="list-inline p-3 m-0 pb-0">
                {tags.map((tag, index) => (
                  <li key={tag.id} className={`mb-3 px-2 ${index === tags.length - 1 ? '' : ''}`}>
                    <div className={`item d-flex align-items-center justify-content-between ${index === tags.length - 1 ? '' : 'pb-3 border-bottom'}`}>
                      <div className="d-flex align-items-center">
                        <div className={`icon iq-icon-box-2 icon-border-${tag.color} rounded`}>
                          <svg 
                            width="24" 
                            height="24" 
                            xmlns="http://www.w3.org/2000/svg" 
                            fill="none" 
                            viewBox="0 0 24 24" 
                            stroke="currentColor"
                          >
                            <path 
                              strokeLinecap="round" 
                              strokeLinejoin="round" 
                              strokeWidth="2" 
                              d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z" 
                            />
                          </svg>
                        </div>
                        <div className="media-support-info ml-3">
                          <h6 className="mb-0">{tag.name}</h6>
                          <p className="mb-0 font-size-12">{tag.count} Notes</p>
                        </div>
                      </div>
                      <div className="dropdown">
                        <span 
                          className="dropdown-toggle" 
                          id={`tag-dropdown-${tag.id}`} 
                          data-toggle="dropdown"
                        >
                          <i className="ri-more-2-fill"></i>
                        </span>
                        <div className="dropdown-menu" aria-labelledby={`tag-dropdown-${tag.id}`}>
                          <a 
                            className="dropdown-item" 
                            href="#" 
                            onClick={(e) => { e.preventDefault(); handleRename(tag); }}
                          >
                            <i className="ri-pencil-line mr-2"></i>Rename
                          </a>
                          <a 
                            className="dropdown-item" 
                            href="#" 
                            onClick={(e) => { e.preventDefault(); handleDelete(tag.id); }}
                          >
                            <i className="ri-delete-bin-line mr-2"></i>Delete
                          </a>
                        </div>
                      </div>
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      </div>

      {/* Create Tag Modal */}
      {showCreateModal && (
        <div className="modal fade show d-block" tabIndex={-1} role="dialog">
          <div className="modal-dialog modal-dialog-centered" role="document">
            <div className="modal-content">
              <div className="modal-body">
                <div className="popup text-left">
                  <h4 className="mb-4">Create New Tag</h4>
                  <div className="content create-workform">
                    <div className="form-group">
                      <label className="form-label">Tag Name:</label>
                      <input 
                        type="text" 
                        className="form-control" 
                        placeholder="Enter tag name" 
                      />
                    </div>
                    <div className="mt-4">
                      <button 
                        type="button" 
                        className="btn btn-primary mr-2"
                        onClick={() => setShowCreateModal(false)}
                      >
                        Create
                      </button>
                      <button 
                        type="button" 
                        className="btn btn-secondary"
                        onClick={() => setShowCreateModal(false)}
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
          <div className="modal-backdrop fade show" onClick={() => setShowCreateModal(false)}></div>
        </div>
      )}

      {/* Rename Tag Modal */}
      {showRenameModal && selectedTag && (
        <div className="modal fade show d-block" tabIndex={-1} role="dialog">
          <div className="modal-dialog modal-dialog-centered" role="document">
            <div className="modal-content">
              <div className="modal-body">
                <div className="popup text-left">
                  <h4 className="mb-4">Rename Your Tag</h4>
                  <div className="content create-workform">
                    <div className="form-group">
                      <label className="form-label">Tag Name:</label>
                      <input 
                        type="text" 
                        className="form-control" 
                        defaultValue={selectedTag.name}
                      />
                    </div>
                    <div className="mt-4">
                      <button 
                        type="button" 
                        className="btn btn-primary mr-2"
                        onClick={() => setShowRenameModal(false)}
                      >
                        Save
                      </button>
                      <button 
                        type="button" 
                        className="btn btn-secondary"
                        onClick={() => setShowRenameModal(false)}
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
          <div className="modal-backdrop fade show" onClick={() => setShowRenameModal(false)}></div>
        </div>
      )}
    </>
  );
};

export default TagSidebar;
