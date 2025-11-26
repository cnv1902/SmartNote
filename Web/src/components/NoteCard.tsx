import React from 'react';
import type { Note } from '../types';

interface NoteCardProps {
  note: Note;
  onView: (id: string) => void;
  onEdit: (id: string) => void;
  onDelete: (id: string) => void;
  onPin?: (id: string) => void;
  onFavorite?: (id: string) => void;
}

const NoteCard: React.FC<NoteCardProps> = ({
  note,
  onView,
  onEdit,
  onDelete,
  onPin,
  onFavorite,
}) => {
  const [showDropdown, setShowDropdown] = React.useState(false);

  const getIconSvg = (type: Note['type']) => {
    switch (type) {
      case 'info':
        return (
          <svg
            width="23"
            height="23"
            xmlns="http://www.w3.org/2000/svg"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth="2"
              d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"
            />
          </svg>
        );
      case 'success':
        return (
          <svg
            width="23"
            height="23"
            xmlns="http://www.w3.org/2000/svg"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth="2"
              d="M7 8h10M7 12h4m1 8l-4-4H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-3l-4 4z"
            />
          </svg>
        );
      default:
        return (
          <svg
            width="23"
            height="23"
            xmlns="http://www.w3.org/2000/svg"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth="2"
              d="M12 6V4m0 2a2 2 0 100 4m0-4a2 2 0 110 4m-6 8a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4m6 6v10m6-2a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4"
            />
          </svg>
        );
    }
  };

  return (
    <div className={`card card-block card-stretch card-height card-bottom-border-${note.type} note-detail`}>
      <div className="card-header d-flex justify-content-between pb-1">
        <div className={`icon iq-icon-box-2 icon-border-${note.type} rounded`}>
          {getIconSvg(note.type)}
        </div>
        <div className="card-header-toolbar d-flex align-items-center">
          {note.isPinned && onPin && (
            <a
              href="#"
              onClick={(e) => {
                e.preventDefault();
                onPin(note.id);
              }}
              title="pin content"
            >
              <i className="las la-thumbtack mr-2"></i>
            </a>
          )}
          {note.isFavorite && onFavorite && (
            <a
              href="#"
              onClick={(e) => {
                e.preventDefault();
                onFavorite(note.id);
              }}
              title="favorite"
            >
              <i className="lar la-heart mr-2"></i>
            </a>
          )}
          <div className="dropdown">
            <span
              className="dropdown-toggle dropdown-bg"
              onClick={() => setShowDropdown(!showDropdown)}
              role="button"
            >
              <i className="ri-more-fill"></i>
            </span>
            {showDropdown && (
              <div className="dropdown-menu dropdown-menu-right show">
                <a
                  href="#"
                  className="dropdown-item"
                  onClick={(e) => {
                    e.preventDefault();
                    onView(note.id);
                    setShowDropdown(false);
                  }}
                >
                  <i className="las la-eye mr-3"></i>View
                </a>
                <a
                  href="#"
                  className="dropdown-item"
                  onClick={(e) => {
                    e.preventDefault();
                    onEdit(note.id);
                    setShowDropdown(false);
                  }}
                >
                  <i className="las la-pen mr-3"></i>Edit
                </a>
                <a
                  href="#"
                  className="dropdown-item"
                  onClick={(e) => {
                    e.preventDefault();
                    onDelete(note.id);
                    setShowDropdown(false);
                  }}
                >
                  <i className="las la-trash-alt mr-3"></i>Delete
                </a>
              </div>
            )}
          </div>
        </div>
      </div>
      <div className="card-body rounded">
        <h4 className="card-title">{note.title}</h4>
        {note.tasks && note.tasks.length > 0 ? (
          <div>
            {note.tasks.map((task) => (
              <div key={task.id} className="checkbox mb-2">
                <input
                  type="checkbox"
                  className="checkbox-input mr-3"
                  id={task.id}
                  checked={task.completed}
                  readOnly
                />
                <label htmlFor={task.id} className="note-checkbox mb-0">
                  {task.text}
                </label>
              </div>
            ))}
          </div>
        ) : note.images && note.images.length > 0 ? (
          <ul className="row mb-0 p-0 list-inline flex-wrap align-items-center">
            {note.images.map((img, idx) => (
              <li key={idx} className="col-4">
                <a href="#">
                  <img src={img} className="img-fluid note-image rounded" alt="" />
                </a>
              </li>
            ))}
          </ul>
        ) : (
          <p className="mb-3 card-description short">{note.description}</p>
        )}
        {note.link && (
          <p className="text-underline ellipsis-text short">{note.link}</p>
        )}
      </div>
      <div className="card-footer">
        <div className={`d-flex align-items-center justify-content-between note-text note-text-${note.type}`}>
          <a href="#" className="">
            <i className={`las ${note.shared ? 'la-user-friends' : 'la-user'} mr-2 font-size-20`}></i>
            {note.shared ? `${note.shareCount || 0} share` : 'Only You'}
          </a>
          <a href="#" className="">
            <i className="las la-calendar mr-2 font-size-20"></i>
            {note.date}
          </a>
        </div>
      </div>
    </div>
  );
};

export default NoteCard;
