import React, { useState } from 'react';
import type { FormEvent } from 'react';
import AuthLayout from '../layouts/AuthLayout';

const SignIn: React.FC = () => {
  const [email, setEmail] = useState<string>('');
  const [password, setPassword] = useState<string>('');
  const [rememberMe, setRememberMe] = useState<boolean>(false);
  const [loading, setLoading] = useState<boolean>(false);

  const handleSubmit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setLoading(true);
    {/* Add authentication logic here */}
    console.log({ email, password, rememberMe });
  };

  return (
    <AuthLayout loading={loading}>
      <h3 className="mb-2">Sign In</h3>
      <p>Login to stay connected.</p>
      <form onSubmit={handleSubmit}>
        <div className="row">
          <div className="col-lg-12">
            <div className="floating-label form-group">
              <input
                className="floating-input form-control"
                type="email"
                placeholder=" "
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
              <label>Email</label>
            </div>
          </div>
          <div className="col-lg-12">
            <div className="floating-label form-group">
              <input
                className="floating-input form-control"
                type="password"
                placeholder=" "
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
              <label>Password</label>
            </div>
          </div>
          <div className="col-lg-6">
            <div className="custom-control custom-checkbox mb-3 text-left">
              <input
                type="checkbox"
                className="custom-control-input"
                id="customCheck1"
                checked={rememberMe}
                onChange={(e) => setRememberMe(e.target.checked)}
              />
              <label className="custom-control-label" htmlFor="customCheck1">
                Remember Me
              </label>
            </div>
          </div>
          <div className="col-lg-6">
            <a href="/auth-recoverpw" className="text-primary float-right">
              Forgot Password?
            </a>
          </div>
        </div>
        <button type="submit" className="btn btn-primary" disabled={loading}>
          Sign In
        </button>
        <p className="mt-3 mb-0">
          Create an Account <a href="/sign-up" className="text-primary"><b>Sign Up</b></a>
        </p>
      </form>
    </AuthLayout>
  );
};

export default SignIn;
