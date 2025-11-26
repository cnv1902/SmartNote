import React from 'react';

interface LoaderProps {
  visible?: boolean;
}

const Loader: React.FC<LoaderProps> = ({ visible = true }) => {
  if (!visible) return null;

  return (
    <div id="loading">
      <div id="loading-center"></div>
    </div>
  );
};

export default Loader;
