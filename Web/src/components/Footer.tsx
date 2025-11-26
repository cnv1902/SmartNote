import React from 'react';

const Footer: React.FC = () => {
  const currentYear = new Date().getFullYear();

  return (
    <footer className="iq-footer">
      <div className="container-fluid">
        <div className="row">
          <div className="col-lg-6">
            <ul className="list-inline mb-0">
              <li className="list-inline-item mr-3">
                <a href="#">Chính sách bảo mật</a>
              </li>
              <li className="list-inline-item">
                <a href="#">Điều khoản sử dụng</a>
              </li>
            </ul>
          </div>
          <div className="col-lg-6 text-right">
            <span className="text-secondary mr-3">{currentYear}©</span>
            <a href="#">Smart Note</a>.
          </div>
        </div>
      </div>
    </footer>
  );
};

export default Footer;
