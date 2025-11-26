import SignIn from './pages/SignIn';
import SignUp from './pages/SignUp';
import Dashboard from './pages/Dashboard';

function App() {
  const currentPath = window.location.pathname;

  const renderPage = () => {
    switch (currentPath) {
      case '/sign-in':
        return <SignIn />;
      case '/sign-up':
        return <SignUp />;
      case '/dashboard':
      case '/':
      default:
        return <Dashboard />;
    }
  };

  return <>{renderPage()}</>;
}

export default App;
