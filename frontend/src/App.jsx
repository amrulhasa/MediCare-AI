
import { useState } from "react";
import { useAuth } from "./context/useAuth.js";
import { authAPI } from "./api";

import { Routes, Route } from "react-router-dom";

import EmailVerification from "./pages/EmailVerification.jsx";
import ResetPassword from "./pages/ResetPassword.jsx";

import PlatformAdminDashboard from "./dashboards/PlatformAdminDashboard.jsx";
import OwnerDashboard from "./dashboards/OwnerDashboard.jsx";
import PharmacyDashboard from "./dashboards/PharmacyDashboard";

const initialForm = {
  username: "",
  email: "",
  password: "",
  confirm_password: "",
  owner_name: "",
  phone: "",
  pharmacy_name: "",
  pharmacy_email: "",
  pharmacy_phone: "",
  pharmacy_address: "",
};

function Dashboard({ user, logout }) {
  const role = user?.role || user?.user_type || "staff";

  const dashboardTitle =
    role === "pharmacy_owner"
      ? "Pharmacy Owner Dashboard"
      : "Staff Dashboard";

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="bg-teal-800 text-white px-6 py-5 flex justify-between items-center">
        <h1 className="text-xl font-bold">MediCare AI</h1>

        <button
          onClick={logout}
          className="bg-white text-teal-800 px-4 py-2 rounded-lg font-semibold"
        >
          Logout
        </button>
      </header>

      <main className="max-w-6xl mx-auto p-6 md:p-10">
        <div className="bg-white rounded-2xl shadow-sm p-8">
          <p className="text-teal-700 font-semibold text-sm mb-2">
            WELCOME TO MEDICARE AI
          </p>

          <h2 className="text-3xl font-bold text-slate-800 mb-4">
            {dashboardTitle}
          </h2>

          <p className="text-slate-600">
            Login successful. You are authenticated.
          </p>

          <div className="mt-8 border-t pt-6">
            <p className="text-sm text-slate-500">Username</p>
            <p className="font-semibold text-slate-800">
              {user?.username || "Authenticated User"}
            </p>

            <p className="text-sm text-slate-500 mt-4">Role</p>
            <p className="font-semibold text-slate-800">{role}</p>
          </div>

          <div className="mt-8 bg-blue-50 border border-blue-200 rounded-xl p-5">
            <h3 className="font-bold text-blue-900 mb-2">
              Staff Dashboard
            </h3>

            <p className="text-blue-800 text-sm">
              Your role-specific dashboard will appear here.
            </p>
          </div>
        </div>
      </main>
    </div>
  );
}

function OnboardingDashboard({ data, logout }) {
  const owner = data.owner;
  const pharmacy = data.pharmacy;

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="bg-teal-800 text-white px-6 py-5 flex justify-between items-center">
        <h1 className="text-xl font-bold">MediCare AI</h1>

        <button
          onClick={logout}
          className="bg-white text-teal-800 px-4 py-2 rounded-lg font-semibold"
        >
          Logout
        </button>
      </header>

      <main className="max-w-4xl mx-auto p-6 md:p-10">
        <div className="bg-white rounded-2xl shadow-sm p-8">
          <p className="text-teal-700 font-semibold text-sm mb-2">
            REGISTRATION SUCCESSFUL
          </p>

          <h2 className="text-3xl font-bold text-slate-800 mb-3">
            Welcome, {owner.username}!
          </h2>

          <p className="text-slate-600 mb-8">{data.message}</p>

          <div className="grid md:grid-cols-2 gap-5">
            <div className="border border-amber-200 bg-amber-50 rounded-xl p-5">
              <h3 className="font-bold text-amber-900 mb-2">
                Email Verification
              </h3>

              <p className="text-sm text-amber-800">
                Pending — Please check {owner.email} and verify your email
                address.
              </p>
            </div>

            <div className="border border-blue-200 bg-blue-50 rounded-xl p-5">
              <h3 className="font-bold text-blue-900 mb-2">
                Pharmacy Approval
              </h3>

              <p className="text-sm text-blue-800">
                {pharmacy.status === "pending"
                  ? "Pending — Waiting for Platform Admin approval."
                  : `Current status: ${pharmacy.status}`}
              </p>
            </div>
          </div>

          <div className="mt-8 border-t pt-6">
            <h3 className="font-bold text-slate-800 text-lg mb-4">
              Registration Details
            </h3>

            <div className="grid sm:grid-cols-2 gap-5">
              <div>
                <p className="text-sm text-slate-500">Owner Username</p>
                <p className="font-semibold">{owner.username}</p>
              </div>

              <div>
                <p className="text-sm text-slate-500">Owner Email</p>
                <p className="font-semibold">{owner.email}</p>
              </div>

              <div>
                <p className="text-sm text-slate-500">Pharmacy Name</p>
                <p className="font-semibold">{pharmacy.name}</p>
              </div>

              <div>
                <p className="text-sm text-slate-500">Pharmacy ID</p>
                <p className="font-semibold">{pharmacy.id}</p>
              </div>
            </div>
          </div>

          <div className="mt-8 rounded-xl bg-slate-100 p-5">
            <h3 className="font-bold text-slate-800 mb-2">
              What happens next?
            </h3>

            <ol className="list-decimal pl-5 text-sm text-slate-600 space-y-2">
              <li>
                Verify your email using the verification link sent to your
                inbox.
              </li>
              <li>Wait for Platform Admin to approve your pharmacy.</li>
              <li>
                After both requirements are complete, sign in to access your
                Owner Dashboard.
              </li>
            </ol>
          </div>

          <p className="mt-6 text-sm text-slate-500">
            This is a limited onboarding screen. Pharmacy operations and staff
            management are not available here.
          </p>
        </div>
      </main>
    </div>
  );
}

function AuthPages() {
  const {
    login,
    logout,
    registerOwner,
    isAuthenticated,
    isOnboarding,
    onboardingData,
    user,
  } = useAuth();

  const [page, setPage] = useState("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [form, setForm] = useState(initialForm);
  const [resetEmail, setResetEmail] = useState("");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const updateForm = (e) => {
    const { name, value } = e.target;

    setForm((previous) => ({
      ...previous,
      [name]: value,
    }));
  };

  const handleLogin = async (e) => {
    e.preventDefault();

    setError("");
    setSuccess("");
    setLoading(true);

    try {
      await login({
        username: username.trim(),
        password,
      });

      setPassword("");
    } catch (err) {
      setError(
        err.message || "Login failed. Please check your credentials."
      );
    } finally {
      setLoading(false);
    }
  };

  const handleRegistration = async (e) => {
    e.preventDefault();

    setError("");
    setSuccess("");
    setLoading(true);

    try {
      await registerOwner(form);
      setForm(initialForm);
    } catch (err) {
      setError(err.message || "Registration failed. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const handlePasswordReset = async (e) => {
    e.preventDefault();

    setError("");
    setSuccess("");
    setLoading(true);

    try {
      const response = await authAPI.requestPasswordReset(
        resetEmail.trim()
      );

      setSuccess(
        response.message ||
          "If the email is registered, password reset instructions will be sent."
      );

      setResetEmail("");
    } catch (err) {
      setError(
        err.message || "Unable to process the password reset request."
      );
    } finally {
      setLoading(false);
    }
  };

  const changePage = (nextPage) => {
    setPage(nextPage);
    setError("");
    setSuccess("");
  };

 // Role-based dashboard routing
if (isAuthenticated) {
  if (user?.role === "platform_admin") {
    return <PlatformAdminDashboard />;
  }

  const operationalRoles = [
    "pharmacy_owner",
    "manager",
    "pharmacist",
    "cashier",
    "inventory_manager",
    "accountant",
  ];

  if (operationalRoles.includes(user?.role)) {
    return <PharmacyDashboard />;
  }

  return <Dashboard user={user} logout={logout} />;
}

  if (isOnboarding && onboardingData) {
    return (
      <OnboardingDashboard
        data={onboardingData}
        logout={logout}
      />
    );
  }

  const inputClass =
    "w-full px-4 py-3 border border-slate-200 rounded-xl outline-none focus:ring-2 focus:ring-teal-500 focus:border-teal-500 disabled:bg-slate-100";

  const labelClass = "block text-sm font-semibold text-slate-700 mb-2";

  return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4">
      <div className="w-full max-w-6xl bg-white rounded-3xl shadow-xl overflow-hidden grid md:grid-cols-2">
        <div className="bg-gradient-to-br from-teal-700 to-emerald-900 text-white p-10 md:p-14 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-3 mb-16">
              <div className="bg-white text-teal-700 w-12 h-12 rounded-xl flex items-center justify-center text-2xl font-bold">
                M
              </div>

              <h1 className="text-2xl font-bold">MediCare AI</h1>
            </div>

            <h2 className="text-4xl font-bold leading-tight mb-6">
              Smart Pharmacy
              <br />
              Management
            </h2>

            <p className="text-teal-100 text-lg leading-8">
              Manage your pharmacy efficiently with intelligent inventory
              tracking, sales analytics and AI-powered business insights.
            </p>
          </div>

          <div className="mt-16">
            <div className="grid grid-cols-2 gap-4">
              <div className="bg-white/10 rounded-xl p-4">
                <p className="text-2xl font-bold">AI</p>
                <p className="text-sm text-teal-100">Smart Insights</p>
              </div>

              <div className="bg-white/10 rounded-xl p-4">
                <p className="text-2xl font-bold">24/7</p>
                <p className="text-sm text-teal-100">Pharmacy Access</p>
              </div>
            </div>

            <p className="text-xs text-teal-200 mt-10">
              © 2026 MediCare AI. All rights reserved.
            </p>
          </div>
        </div>

        <div className="p-8 md:p-12 flex flex-col justify-center">
          <div className="max-w-md w-full mx-auto">
            {page === "login" && (
              <>
                <p className="text-teal-700 font-semibold text-sm mb-3">
                  WELCOME BACK
                </p>

                <h2 className="text-3xl font-bold text-slate-800 mb-3">
                  Sign in to your account
                </h2>

                <p className="text-slate-500 mb-8">
                  Enter your credentials to access your pharmacy dashboard.
                </p>

                <form onSubmit={handleLogin} className="space-y-5">
                  <div>
                    <label className={labelClass}>Username</label>

                    <input
                      className={inputClass}
                      value={username}
                      onChange={(e) => setUsername(e.target.value)}
                      placeholder="Enter your username"
                      autoComplete="username"
                      required
                      disabled={loading}
                    />
                  </div>

                  <div>
                    <label className={labelClass}>Password</label>

                    <div className="relative">
                      <input
                        className={`${inputClass} pr-16`}
                        type={showPassword ? "text" : "password"}
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        placeholder="Enter your password"
                        autoComplete="current-password"
                        required
                        disabled={loading}
                      />

                      <button
                        type="button"
                        onClick={() => setShowPassword(!showPassword)}
                        className="absolute right-4 top-1/2 -translate-y-1/2 text-sm text-teal-700 font-medium"
                      >
                        {showPassword ? "Hide" : "Show"}
                      </button>
                    </div>
                  </div>

                  {error && (
                    <p
                      role="alert"
                      className="text-sm text-red-700 bg-red-50 border border-red-200 rounded-lg p-3"
                    >
                      {error}
                    </p>
                  )}

                  <div className="text-right">
                    <button
                      type="button"
                      onClick={() => changePage("forgot")}
                      className="text-sm text-teal-700 font-semibold hover:underline"
                    >
                      Forgot Password?
                    </button>
                  </div>

                  <button
                    disabled={loading}
                    className="w-full bg-teal-700 hover:bg-teal-800 disabled:bg-teal-400 text-white font-semibold py-3.5 rounded-xl"
                  >
                    {loading ? "Signing in..." : "Sign In"}
                  </button>
                </form>

                <p className="mt-7 text-center text-sm text-slate-600">
                  Don&apos;t have an account?{" "}
                  <button
                    onClick={() => changePage("signup")}
                    className="text-teal-700 font-bold hover:underline"
                  >
                    Create Pharmacy Account
                  </button>
                </p>
              </>
            )}

            {page === "signup" && (
              <>
                <p className="text-teal-700 font-semibold text-sm mb-3">
                  GET STARTED
                </p>

                <h2 className="text-3xl font-bold text-slate-800 mb-2">
                  Create your pharmacy account
                </h2>

                <p className="text-slate-500 mb-7 text-sm">
                  Register as a pharmacy owner. Your pharmacy will require
                  email verification and Platform Admin approval.
                </p>

                <form onSubmit={handleRegistration} className="space-y-4">
                  <h3 className="font-bold text-slate-800 border-b pb-2">
                    Owner Information
                  </h3>

                  <div>
                    <label className={labelClass}>Owner Name</label>
                    <input
                      className={inputClass}
                      name="owner_name"
                      value={form.owner_name}
                      onChange={updateForm}
                      required
                      disabled={loading}
                    />
                  </div>

                  <div>
                    <label className={labelClass}>Username</label>
                    <input
                      className={inputClass}
                      name="username"
                      value={form.username}
                      onChange={updateForm}
                      autoComplete="username"
                      required
                      disabled={loading}
                    />
                  </div>

                  <div>
                    <label className={labelClass}>Owner Email</label>
                    <input
                      className={inputClass}
                      type="email"
                      name="email"
                      value={form.email}
                      onChange={updateForm}
                      autoComplete="email"
                      required
                      disabled={loading}
                    />
                  </div>

                  <div>
                    <label className={labelClass}>Owner Phone</label>
                    <input
                      className={inputClass}
                      type="tel"
                      name="phone"
                      value={form.phone}
                      onChange={updateForm}
                      required
                      disabled={loading}
                    />
                  </div>

                  <div>
                    <label className={labelClass}>Password</label>
                    <input
                      className={inputClass}
                      type="password"
                      name="password"
                      value={form.password}
                      onChange={updateForm}
                      minLength={8}
                      autoComplete="new-password"
                      required
                      disabled={loading}
                    />
                  </div>

                  <div>
                    <label className={labelClass}>Confirm Password</label>
                    <input
                      className={inputClass}
                      type="password"
                      name="confirm_password"
                      value={form.confirm_password}
                      onChange={updateForm}
                      minLength={8}
                      autoComplete="new-password"
                      required
                      disabled={loading}
                    />
                  </div>

                  <h3 className="font-bold text-slate-800 border-b pb-2 pt-3">
                    Pharmacy Information
                  </h3>

                  <div>
                    <label className={labelClass}>Pharmacy Name</label>
                    <input
                      className={inputClass}
                      name="pharmacy_name"
                      value={form.pharmacy_name}
                      onChange={updateForm}
                      required
                      disabled={loading}
                    />
                  </div>

                  <div>
                    <label className={labelClass}>Pharmacy Email</label>
                    <input
                      className={inputClass}
                      type="email"
                      name="pharmacy_email"
                      value={form.pharmacy_email}
                      onChange={updateForm}
                      required
                      disabled={loading}
                    />
                  </div>

                  <div>
                    <label className={labelClass}>Pharmacy Phone</label>
                    <input
                      className={inputClass}
                      type="tel"
                      name="pharmacy_phone"
                      value={form.pharmacy_phone}
                      onChange={updateForm}
                      required
                      disabled={loading}
                    />
                  </div>

                  <div>
                    <label className={labelClass}>Pharmacy Address</label>
                    <textarea
                      className={inputClass}
                      name="pharmacy_address"
                      value={form.pharmacy_address}
                      onChange={updateForm}
                      rows={3}
                      required
                      disabled={loading}
                    />
                  </div>

                  {error && (
                    <p
                      role="alert"
                      className="text-sm text-red-700 bg-red-50 border border-red-200 rounded-lg p-3"
                    >
                      {error}
                    </p>
                  )}

                  <button
                    disabled={loading}
                    className="w-full bg-teal-700 hover:bg-teal-800 disabled:bg-teal-400 text-white font-semibold py-3.5 rounded-xl"
                  >
                    {loading ? "Creating Account..." : "Create Pharmacy Account"}
                  </button>
                </form>

                <p className="mt-6 text-center text-sm text-slate-600">
                  Already have an account?{" "}
                  <button
                    onClick={() => changePage("login")}
                    className="text-teal-700 font-bold hover:underline"
                  >
                    Sign In
                  </button>
                </p>
              </>
            )}

            {page === "forgot" && (
              <>
                <p className="text-teal-700 font-semibold text-sm mb-3">
                  ACCOUNT RECOVERY
                </p>

                <h2 className="text-3xl font-bold text-slate-800 mb-3">
                  Forgot Password?
                </h2>

                <p className="text-slate-500 mb-8">
                  Enter your registered email address. If it is associated
                  with an account, password reset instructions will be sent.
                </p>

                <form onSubmit={handlePasswordReset} className="space-y-5">
                  <div>
                    <label className={labelClass}>Email Address</label>

                    <input
                      className={inputClass}
                      type="email"
                      value={resetEmail}
                      onChange={(e) => setResetEmail(e.target.value)}
                      required
                      disabled={loading}
                      placeholder="Enter your registered email"
                    />
                  </div>

                  {error && (
                    <p
                      role="alert"
                      className="text-sm text-red-700 bg-red-50 border border-red-200 rounded-lg p-3"
                    >
                      {error}
                    </p>
                  )}

                  {success && (
                    <p
                      role="status"
                      className="text-sm text-green-700 bg-green-50 border border-green-200 rounded-lg p-3"
                    >
                      {success}
                    </p>
                  )}

                  <button
                    disabled={loading}
                    className="w-full bg-teal-700 hover:bg-teal-800 disabled:bg-teal-400 text-white font-semibold py-3.5 rounded-xl"
                  >
                    {loading ? "Sending..." : "Send Reset Instructions"}
                  </button>
                </form>

                <p className="mt-6 text-center text-sm">
                  <button
                    onClick={() => changePage("login")}
                    className="text-teal-700 font-bold hover:underline"
                  >
                    Back to Sign In
                  </button>
                </p>
              </>
            )}

            <div className="mt-8 text-center text-xs text-slate-400">
              Secure Pharmacy Management System
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function App() {
  return (
    <Routes>
      <Route
        path="/verify-email/:uid/:token"
        element={<EmailVerification />}
      />

      <Route
        path="/reset-password/:uid/:token"
        element={<ResetPassword />}
      />

      <Route path="*" element={<AuthPages />} />
    </Routes>
  );
}

export default App;
