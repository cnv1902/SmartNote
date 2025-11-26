import React, { useState } from 'react';

const Sidebar: React.FC = () => {
  const [showDropdown, setShowDropdown] = useState<string | null>(null);

  const toggleDropdown = (id: string) => {
    setShowDropdown(showDropdown === id ? null : id);
  };

  return (
    <div className="iq-sidebar sidebar-default">
      <div className="iq-sidebar-logo d-flex align-items-center justify-content-between">
        <a href="/dashboard" className="header-logo">
          <img
            src="/assets/images/logo.png"
            className="img-fluid rounded-normal light-logo"
            alt="logo"
          />
          <h4 className="logo-title ml-3">NotePlus</h4>
        </a>
        <div className="iq-menu-bt-sidebar">
          <i className="las la-times wrapper-menu"></i>
        </div>
      </div>

      {/* User Dropdown */}
      <div className="sidebar-caption dropdown">
        <a
          href="#"
          className="iq-user-toggle d-flex align-items-center justify-content-between"
          id="dropdownMenuButton"
          onClick={(e) => {
            e.preventDefault();
            toggleDropdown('user');
          }}
        >
          <img
            src="/assets/images/user/1.jpg"
            className="img-fluid rounded avatar-50 mr-3"
            alt="user"
          />
          <div className="caption">
            <h6 className="mb-0 line-height">Bud Wiser</h6>
          </div>
          <i className="las la-angle-down"></i>
        </a>
        {showDropdown === 'user' && (
          <div className="dropdown-menu w-100 border-0 my-2 show">
            <a className="dropdown-item mb-2" href="/user-profile">
              <i className="lar la-user-circle font-size-20 mr-1"></i>
              <span className="mt-2">My Profile</span>
            </a>
            <a className="dropdown-item mb-2" href="/user-profile-edit">
              <i className="las la-user-edit font-size-20 mr-1"></i>
              <span>Edit Profile</span>
            </a>
            <a className="dropdown-item mb-2" href="/user-account-setting">
              <i className="las la-user-cog font-size-20 mr-1"></i>
              <span>Account Settings</span>
            </a>
            <a className="dropdown-item mb-3" href="/user-privacy-setting">
              <i className="las la-user-shield font-size-20 mr-1"></i>
              <span>Privacy Settings</span>
            </a>
            <hr className="my-2" />
            <a className="dropdown-item" href="/sign-in">
              <i className="las la-sign-out-alt font-size-20 mr-1"></i>
              <span>Logout</span>
            </a>
          </div>
        )}
      </div>

      <div className="data-scrollbar" data-scroll="1">
        {/* Search Bar */}
        <div className="iq-search-bar device-search mb-3">
          <form action="#" className="searchbox">
            <a className="search-link" href="#">
              <i className="ri-search-line"></i>
            </a>
            <input type="text" className="text search-input" placeholder="Search" />
          </form>
        </div>

        {/* Add New Button */}
        <div className="sidebar-btn dropdown mb-3">
          <a
            href="#"
            id="dropdownMenuButton01"
            onClick={(e) => {
              e.preventDefault();
              toggleDropdown('addNew');
            }}
            className="btn btn-primary pr-5 position-relative iq-user-toggle d-flex align-items-center justify-content-between"
            style={{ height: '40px' }}
          >
            <span className="btn-title">
              <i className="ri-add-line mr-3"></i>Add New
            </span>
            <span className="note-add-btn" style={{ height: '40px' }}>
              <i className="las la-angle-down"></i>
            </span>
          </a>
          {showDropdown === 'addNew' && (
            <div className="dropdown-menu w-100 border-0 py-3 show">
              <a className="dropdown-item mb-2" href="/page-new-note?type=blank">
                <span>
                  <i className="ri-sticky-note-line mr-3"></i>Blank Notes
                </span>
              </a>
              <a className="dropdown-item mb-2" href="/page-new-note?type=todo">
                <span>
                  <i className="ri-todo-line mr-3"></i>To-do
                </span>
              </a>
              <a className="dropdown-item mb-2" href="/page-new-note?type=essay">
                <span>
                  <i className="ri-booklet-line mr-3"></i>Essay Notes
                </span>
              </a>
              <a className="dropdown-item" href="/page-new-note?type=daily">
                <span>
                  <i className="ri-donut-chart-line mr-3"></i>Daily Reflection
                </span>
              </a>
            </div>
          )}
        </div>

        {/* Navigation Menu */}
        <nav className="iq-sidebar-menu">
          <ul id="iq-sidebar-toggle" className="iq-menu">
            <li className="active">
              <a href="/dashboard" className="svg-icon">
                <i>
                  <svg
                    className="svg-icon"
                    id="iq-main-1"
                    width="20"
                    xmlns="http://www.w3.org/2000/svg"
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth="2"
                      d="M19 20H5a2 2 0 01-2-2V6a2 2 0 012-2h10a2 2 0 012 2v1m2 13a2 2 0 01-2-2V7m2 13a2 2 0 002-2V9a2 2 0 00-2-2h-2m-4-3H9M7 16h6M7 8h6v4H7V8z"
                    />
                  </svg>
                </i>
                <span>Your Notes</span>
              </a>
            </li>

            <li>
              <a
                href="#notebooks"
                className="collapsed svg-icon"
                onClick={(e) => {
                  e.preventDefault();
                  toggleDropdown('notebooks');
                }}
              >
                <i>
                  <svg
                    width="20"
                    className="svg-icon"
                    xmlns="http://www.w3.org/2000/svg"
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth="2"
                      d="M5 19a2 2 0 01-2-2V7a2 2 0 012-2h4l2 2h4a2 2 0 012 2v1M5 19h14a2 2 0 002-2v-5a2 2 0 00-2-2H9a2 2 0 00-2 2v5a2 2 0 01-2 2z"
                    />
                  </svg>
                </i>
                <span>Notebooks</span>
                <i className="las la-angle-right iq-arrow-right arrow-active"></i>
              </a>
              {showDropdown === 'notebooks' && (
                <ul className="iq-submenu collapse show">
                  <li>
                    <a href="/page-project-plans" className="svg-icon">
                      <i>
                        <svg
                          width="20"
                          className="svg-icon"
                          xmlns="http://www.w3.org/2000/svg"
                          fill="none"
                          viewBox="0 0 24 24"
                          stroke="currentColor"
                        >
                          <path
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            strokeWidth="2"
                            d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z"
                          />
                        </svg>
                      </i>
                      <span>Project Plans</span>
                    </a>
                  </li>
                  <li>
                    <a href="/page-routinenotes" className="svg-icon">
                      <i>
                        <svg
                          width="20"
                          className="svg-icon"
                          xmlns="http://www.w3.org/2000/svg"
                          fill="none"
                          viewBox="0 0 24 24"
                          stroke="currentColor"
                        >
                          <path
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            strokeWidth="2"
                            d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z"
                          />
                        </svg>
                      </i>
                      <span>Routine Notes</span>
                    </a>
                  </li>
                  <li>
                    <a href="/page-planning" className="svg-icon">
                      <i>
                        <svg
                          width="20"
                          className="svg-icon"
                          xmlns="http://www.w3.org/2000/svg"
                          fill="none"
                          viewBox="0 0 24 24"
                          stroke="currentColor"
                        >
                          <path
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            strokeWidth="2"
                            d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z"
                          />
                        </svg>
                      </i>
                      <span>Planning</span>
                    </a>
                  </li>
                </ul>
              )}
            </li>

            <li>
              <a href="/page-reminder" className="svg-icon">
                <i>
                  <svg
                    width="20"
                    className="svg-icon"
                    xmlns="http://www.w3.org/2000/svg"
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth="2"
                      d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
                    />
                  </svg>
                </i>
                <span>Reminder</span>
              </a>
            </li>

            <li>
              <a href="#" className="svg-icon">
                <i>
                  <svg
                    width="20"
                    className="svg-icon"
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
                </i>
                <span>Tags</span>
              </a>
            </li>

            <li>
              <a href="/page-bin" className="svg-icon">
                <i>
                  <svg
                    width="20"
                    className="svg-icon"
                    xmlns="http://www.w3.org/2000/svg"
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth="2"
                      d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                    />
                  </svg>
                </i>
                <span>Bin</span>
              </a>
            </li>
          </ul>
        </nav>

        {/* Sidebar Bottom */}
        <div id="sidebar-bottom" className="position-relative sidebar-bottom">
          <div className="card rounded shadow-none">
            <div className="card-body">
              <div className="sidebarbottom-content">
                <div className="image">
                  <img
                    src="/assets/images/layouts/side-bkg.png"
                    className="img-fluid"
                    alt="side-bkg"
                  />
                </div>
                <p className="mb-0">Set Buisness Account To Explore Premiun Features</p>
                <button type="button" className="btn bg-primary mt-3">
                  Upgrade
                </button>
              </div>
            </div>
          </div>
        </div>
        <div className="p-3"></div>
      </div>
    </div>
  );
};

export default Sidebar;
