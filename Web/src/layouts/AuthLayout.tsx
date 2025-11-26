import React, { type ReactNode, useEffect } from 'react';
import Loader from '../components/Loader';

interface AuthLayoutProps {
  children: ReactNode;
  loading?: boolean;
}

const AuthLayout: React.FC<AuthLayoutProps> = ({ children, loading = false }) => {
  useEffect(() => {
    // Remove noteplus-layout class for auth pages
    document.body.className = '';
  }, []);

  return (
    <>
      <Loader visible={loading} />
      
      <div className="wrapper">
        <section className="login-content">
          <div className="container h-100">
            <div className="row justify-content-center align-items-center height-self-center">
              <div className="col-md-5 col-sm-12 col-12 align-self-center">
                <div className="sign-user_card">
                  <div className="logo-detail">
                    <div className="d-flex align-items-center">
                      <img 
                        src="/assets/images/logo.png" 
                        className="img-fluid rounded-normal light-logo logo" 
                        alt="logo" 
                      />
                      <h4 className="logo-title ml-3">NotePlus</h4>
                    </div>
                  </div>
                  
                  {children}
                </div>
              </div>
            </div>
          </div>
        </section>
      </div>
    </>
  );
};

export default AuthLayout;
