
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { authAPI } from "../api";

export default function EmailVerification() {
  const { uid, token } = useParams();

  const [status, setStatus] = useState("loading");
  const [message, setMessage] = useState(
    "Please wait while we verify your email address."
  );

  useEffect(() => {
    let active = true;

    async function verifyEmail() {
      try {
        const response = await authAPI.verifyEmail(uid, token);

        if (!active) return;

        setStatus("success");
        setMessage(
          response.message || "Your email has been verified successfully."
        );
      } catch (error) {
        if (!active) return;

        setStatus("error");
        setMessage(
          error.message || "This verification link is invalid or expired."
        );
      }
    }

    verifyEmail();

    return () => {
      active = false;
    };
  }, [uid, token]);

  return (
    <main className="min-h-screen bg-slate-50 flex items-center justify-center p-4">
      <section className="w-full max-w-lg bg-white rounded-2xl shadow-lg p-8 text-center">
        <div className="text-3xl font-bold text-teal-700 mb-6">
          MediCare AI
        </div>

        {status === "loading" && (
          <>
            <div className="mx-auto mb-5 h-10 w-10 rounded-full border-4 border-teal-100 border-t-teal-700 animate-spin" />
            <h1 className="text-2xl font-bold text-slate-800 mb-3">
              Verifying Email
            </h1>
          </>
        )}

        {status === "success" && (
          <>
            <div className="text-5xl mb-5">✓</div>
            <h1 className="text-2xl font-bold text-green-700 mb-3">
              Email Verified!
            </h1>
          </>
        )}

        {status === "error" && (
          <>
            <div className="text-5xl mb-5">!</div>
            <h1 className="text-2xl font-bold text-red-700 mb-3">
              Verification Failed
            </h1>
          </>
        )}

        <p className="text-slate-600 leading-7">{message}</p>

        {status === "success" && (
          <p className="mt-4 text-sm text-slate-500">
            You can now sign in. Your pharmacy must still be approved by the
            Platform Admin before operational access is available.
          </p>
        )}

        {status !== "loading" && (
          <Link
            to="/"
            className="inline-block mt-7 bg-teal-700 hover:bg-teal-800 text-white font-semibold px-6 py-3 rounded-xl"
          >
            Go to Sign In
          </Link>
        )}
      </section>
    </main>
  );
}
