import React, { type ReactNode, useEffect } from 'react';
import Navbar from '../components/Navbar';
import Sidebar from '../components/Sidebar';
import Footer from '../components/Footer';
import TagSidebar from '../components/TagSidebar';
import Loader from '../components/Loader';

interface MainLayoutProps {
  children: ReactNode;
  showRightSidebar?: boolean;
    loading?: boolean;
}

const MainLayout: React.FC<MainLayoutProps> = ({ children, loading = false}) => {
  useEffect(() => {
    // Ensure body has correct class for main layout
    document.body.className = 'noteplus-layout';
  }, []);
  
  return (
    <>
      <Loader visible={loading} />
      <TagSidebar />
        <div className="wrapper">
        <Navbar />    
        <Sidebar />   
        <div className="content-page">
            <div className="container-fluid note-details">
            {children}
            </div>
        </div>
        </div>
      <Footer />
    </>
  );
};

export default MainLayout;
