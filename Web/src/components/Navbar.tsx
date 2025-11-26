import React, { useState } from 'react';

const Navbar: React.FC = () => {
  const [showSearch, setShowSearch] = useState(false);
  const [showMailDropdown, setShowMailDropdown] = useState(false);
  const [showNotifDropdown, setShowNotifDropdown] = useState(false);
  const [showUserDropdown, setShowUserDropdown] = useState(false);

  return (
    <div className="iq-top-navbar">
      <div className="iq-navbar-custom">
        <nav className="navbar navbar-expand-lg navbar-light p-0">
          <div className="iq-navbar-logo d-flex align-items-center justify-content-between">
            <i className="ri-menu-line wrapper-menu"></i>
            <a href="/dashboard" className="header-logo">
              <img
                src="/assets/images/logo.png"
                className="img-fluid rounded-normal light-logo"
                alt="logo"
              />
            </a>
          </div>
          <div className="d-flex align-items-center">
            <button
              className="navbar-toggler"
              type="button"
              onClick={() => setShowSearch(!showSearch)}
              aria-label="Toggle navigation"
            >
              <i className="ri-menu-3-line"></i>
            </button>
            <div className={`collapse navbar-collapse ${showSearch ? 'show' : ''}`}>
              <ul className="navbar-nav ml-auto navbar-list align-items-center">
                {/* Search */}
                <li className="nav-item nav-icon search-content">
                  <a
                    href="#"
                    className="search-toggle rounded"
                    onClick={(e) => {
                      e.preventDefault();
                      setShowSearch(!showSearch);
                    }}
                  >
                    <i className="ri-search-line"></i>
                  </a>
                  {showSearch && (
                    <div className="iq-search-bar iq-sub-dropdown dropdown-menu show">
                      <form action="#" className="searchbox p-2">
                        <div className="form-group mb-0 position-relative">
                          <input
                            type="text"
                            className="text search-input font-size-12"
                            placeholder="type here to search..."
                          />
                          <a href="#" className="search-link">
                            <i className="las la-search"></i>
                          </a>
                        </div>
                      </form>
                    </div>
                  )}
                </li>

                {/* Mail */}
                <li className="nav-item nav-icon dropdown mail-content">
                  <a
                    href="#"
                    className="search-toggle dropdown-toggle nav-icon-1"
                    onClick={(e) => {
                      e.preventDefault();
                      setShowMailDropdown(!showMailDropdown);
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
                          d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
                        />
                      </svg>
                    </i>
                    <span className="badge badge-primary count-mail mail rounded-circle">2</span>
                    <span className="bg-primary"></span>
                  </a>
                  {showMailDropdown && (
                    <div className="iq-sub-dropdown dropdown-menu show">
                      <div className="card shadow-none m-0">
                        <div className="card-body p-0">
                          <div className="px-3 pt-0 pb-0">
                            <a href="#" className="iq-sub-card">
                              <div className="media align-items-center cust-card py-3 border-bottom">
                                <div>
                                  <img
                                    className="avatar-50 rounded-small"
                                    src="/assets/images/user/01.jpg"
                                    alt="01"
                                  />
                                </div>
                                <div className="media-body ml-3">
                                  <div className="d-flex align-items-center justify-content-between">
                                    <h5 className="mb-0">Emma Watson</h5>
                                    <small className="text-dark">
                                      <b>12 : 47 pm</b>
                                    </small>
                                  </div>
                                  <small className="mb-0">Lorem ipsum dolor sit amet</small>
                                </div>
                              </div>
                            </a>
                            <a href="#" className="iq-sub-card">
                              <div className="media align-items-center cust-card py-3 border-bottom">
                                <div>
                                  <img
                                    className="avatar-50 rounded-small"
                                    src="/assets/images/user/02.jpg"
                                    alt="02"
                                  />
                                </div>
                                <div className="media-body ml-3">
                                  <div className="d-flex align-items-center justify-content-between">
                                    <h5 className="mb-0">Ashlynn Franci</h5>
                                    <small className="text-dark">
                                      <b>11 : 30 pm</b>
                                    </small>
                                  </div>
                                  <small className="mb-0">Lorem ipsum dolor sit amet</small>
                                </div>
                              </div>
                            </a>
                          </div>
                          <a
                            className="btn btn-block btn-primary position-relative text-center"
                            href="#"
                            role="button"
                          >
                            View All
                          </a>
                        </div>
                      </div>
                    </div>
                  )}
                </li>

                {/* Notifications */}
                <li className="nav-item nav-icon dropdown mail-content">
                  <a
                    href="#"
                    className="search-toggle dropdown-toggle nav-icon-1"
                    onClick={(e) => {
                      e.preventDefault();
                      setShowNotifDropdown(!showNotifDropdown);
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
                          d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9"
                        />
                      </svg>
                    </i>
                    <span className="badge badge-primary count-mail rounded-circle">2</span>
                    <span className="bg-primary"></span>
                  </a>
                  {showNotifDropdown && (
                    <div className="iq-sub-dropdown dropdown-menu show">
                      <div className="card shadow-none m-0">
                        <div className="card-body p-0">
                          <div className="px-3 pt-0 pb-0">
                            <a href="#" className="iq-sub-card">
                              <div className="media align-items-center cust-card py-3 border-bottom">
                                <div>
                                  <img
                                    className="avatar-50 rounded-small"
                                    src="/assets/images/user/01.jpg"
                                    alt="01"
                                  />
                                </div>
                                <div className="media-body ml-3">
                                  <div className="d-flex align-items-center justify-content-between">
                                    <h5 className="mb-0">Emma Watson</h5>
                                    <small className="text-dark">
                                      <b>12 : 47 pm</b>
                                    </small>
                                  </div>
                                  <small className="mb-0">Lorem ipsum dolor sit amet</small>
                                </div>
                              </div>
                            </a>
                          </div>
                          <a
                            className="btn btn-block btn-primary position-relative text-center"
                            href="#"
                            role="button"
                          >
                            View All
                          </a>
                        </div>
                      </div>
                    </div>
                  )}
                </li>

                {/* User Profile */}
                <li className="caption-content">
                  <a
                    href="#"
                    className="iq-user-toggle d-flex align-items-center justify-content-between"
                    onClick={(e) => {
                      e.preventDefault();
                      setShowUserDropdown(!showUserDropdown);
                    }}
                  >
                    <img
                      src="/assets/images/user/1.jpg"
                      className="img-fluid rounded avatar-50"
                      alt="user"
                    />
                  </a>
                  {showUserDropdown && (
                    <div className="dropdown-menu dropdown-menu-right w-100 border-0 py-2 show">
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
                      <a className="dropdown-item" href="/user-privacy-setting">
                        <i className="las la-user-shield font-size-20 mr-1"></i>
                        <span>Privacy Settings</span>
                      </a>
                      <hr className="my-1" />
                      <a className="dropdown-item" href="/sign-in">
                        <i className="las la-sign-out-alt font-size-20 mr-1"></i>
                        <span>Logout</span>
                      </a>
                    </div>
                  )}
                </li>
              </ul>
            </div>
          </div>
        </nav>
      </div>
    </div>
  );
};

export default Navbar;
