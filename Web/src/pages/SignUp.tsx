import React, { useState } from 'react';
import type { FormEvent } from 'react';
import AuthLayout from '../layouts/AuthLayout';

const SignUp: React.FC = () => {
  const [firstName, setFirstName] = useState<string>('');
  const [lastName, setLastName] = useState<string>('');
  const [email, setEmail] = useState<string>('');
  const [password, setPassword] = useState<string>('');
  const [confirmPassword, setConfirmPassword] = useState<string>('');
  const [agreeToTerms, setAgreeToTerms] = useState<boolean>(false);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string>('');

  const handleSubmit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setError('');

    if (password !== confirmPassword) {
      setError('Passwords do not match');
      return;
    }

    if (!agreeToTerms) {
      setError('You must agree to the terms of use');
      return;
    }

    setLoading(true);
    {/* Add registration logic here */}
    console.log({ firstName, lastName, email, password });
  };

  return (
    <AuthLayout loading={loading}>
      <h3 className="mb-2">Sign Up</h3>
      <p>Create your account.</p>
      {error && <div className="alert alert-danger">{error}</div>}
      <form onSubmit={handleSubmit}>
        <div className="row">
          <div className="col-lg-6">
            <div className="floating-label form-group">
              <input
                className="floating-input form-control"
                type="text"
                placeholder=" "
                value={firstName}
                onChange={(e) => setFirstName(e.target.value)}
                required
              />
              <label>Full Name</label>
            </div>
          </div>
          <div className="col-lg-6">
            <div className="floating-label form-group">
              <input
                className="floating-input form-control"
                type="text"
                placeholder=" "
                value={lastName}
                onChange={(e) => setLastName(e.target.value)}
                required
              />
              <label>Last Name</label>
            </div>
          </div>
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
          <div className="col-lg-6">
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
            <div className="floating-label form-group">
              <input
                className="floating-input form-control"
                type="password"
                placeholder=" "
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                required
              />
              <label>Confirm Password</label>
            </div>
          </div>
          <div className="col-lg-12">
            <div className="custom-control custom-checkbox mb-3 text-left">
              <input
                type="checkbox"
                className="custom-control-input"
                id="customCheck1"
                checked={agreeToTerms}
                onChange={(e) => setAgreeToTerms(e.target.checked)}
              />
              <label className="custom-control-label" htmlFor="customCheck1">
                I agree with the terms of use
              </label>
            </div>
          </div>
        </div>
        <button type="submit" className="btn btn-primary" disabled={loading}>
          Sign Up
        </button>
        <p className="mt-3 mb-0">
          Already have an Account <a href="/sign-in" className="text-primary"><b>Sign In</b></a>
        </p>
      </form>
    </AuthLayout>
  );
};

export default SignUp;
