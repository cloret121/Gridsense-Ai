// GridSense AI - Firebase Authentication & Protected Session Controller
import {
  auth,
  db,
  setPersistence,
  browserLocalPersistence,
  browserSessionPersistence,
  onAuthStateChanged,
  signInWithEmailAndPassword,
  createUserWithEmailAndPassword,
  updateProfile,
  signOut,
  doc,
  setDoc,
  serverTimestamp
} from "./firebase-config.js";

/**
 * Map Firebase Auth error codes to clear, user-friendly messages.
 */
export function formatAuthError(error) {
  const code = error?.code || "";
  switch (code) {
    case "auth/invalid-credential":
    case "auth/wrong-password":
    case "auth/user-not-found":
      return "Invalid email or password. Please check your credentials and try again.";
    case "auth/invalid-email":
      return "Please enter a valid email address.";
    case "auth/email-already-in-use":
      return "An account with this email address already exists. Please sign in instead.";
    case "auth/weak-password":
      return "Password must be at least 6 characters long.";
    case "auth/user-disabled":
      return "This account has been disabled. Contact your administrator.";
    case "auth/too-many-requests":
      return "Too many unsuccessful attempts. Please wait a moment before trying again.";
    case "auth/network-request-failed":
      return "Network error while contacting Firebase Authentication. Check your connection.";
    case "auth/operation-not-allowed":
      return "Email/Password sign-in is not enabled in Firebase Authentication Console.";
    default:
      return error?.message || "Authentication failed. Please try again.";
  }
}

function getInitials(name, email) {
  const source = (name || "").trim();
  if (source) {
    const parts = source.split(/\s+/).filter(Boolean);
    if (parts.length >= 2) {
      return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
    }
    return source.slice(0, 2).toUpperCase();
  }
  return (email || "GS").slice(0, 2).toUpperCase();
}

function setFormAlert(elementId, message, isError = true) {
  const el = document.getElementById(elementId);
  if (!el) return;
  if (!message) {
    el.classList.add("hidden");
    el.textContent = "";
    return;
  }
  el.textContent = message;
  el.classList.remove("hidden");
  if (isError) {
    el.className =
      "p-3 rounded-lg border text-xs font-mono bg-red-50 dark:bg-red-950/40 border-red-200 dark:border-red-900/60 text-red-700 dark:text-red-300";
  } else {
    el.className =
      "p-3 rounded-lg border text-xs font-mono bg-emerald-50 dark:bg-emerald-950/40 border-emerald-200 dark:border-emerald-900/60 text-emerald-700 dark:text-emerald-300";
  }
}

function setButtonLoading(btn, loading, defaultHtml, loadingLabel) {
  if (!btn) return;
  btn.disabled = loading;
  if (loading) {
    btn.classList.add("opacity-75", "cursor-not-allowed");
    btn.innerHTML = `<span class="material-symbols-outlined text-[18px] spin-continuous">progress_activity</span><span>${loadingLabel}</span>`;
  } else {
    btn.classList.remove("opacity-75", "cursor-not-allowed");
    btn.innerHTML = defaultHtml;
  }
}

/**
 * Entry page (index.html): route authenticated users to dashboard, others to login.
 */
export function initIndexRedirect() {
  onAuthStateChanged(auth, (user) => {
    if (user) {
      window.location.replace("dashboard.html");
    } else {
      window.location.replace("login.html");
    }
  });
}

/**
 * Login page controller (login.html).
 */
export function initLoginPage() {
  const form = document.getElementById("login-form");
  const submitBtn = document.getElementById("login-submit-btn");
  const defaultBtnHtml = submitBtn ? submitBtn.innerHTML : "";

  onAuthStateChanged(auth, (user) => {
    if (user) {
      window.location.replace("dashboard.html");
    }
  });

  if (!form) return;

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    setFormAlert("login-error-box", "");

    const email = (document.getElementById("login-email")?.value || "").trim();
    const password = document.getElementById("login-password")?.value || "";
    const rememberMe = document.getElementById("login-remember")?.checked ?? true;

    if (!email || !password) {
      setFormAlert("login-error-box", "Please enter both your email address and password.");
      return;
    }

    setButtonLoading(submitBtn, true, defaultBtnHtml, "Signing in...");

    try {
      await setPersistence(auth, rememberMe ? browserLocalPersistence : browserSessionPersistence);
      await signInWithEmailAndPassword(auth, email, password);
      setFormAlert("login-error-box", "Authentication verified. Redirecting to dashboard...", false);
      window.location.replace("dashboard.html");
    } catch (error) {
      setFormAlert("login-error-box", formatAuthError(error), true);
      setButtonLoading(submitBtn, false, defaultBtnHtml, "");
    }
  });
}

/**
 * Registration page controller (register.html).
 */
export function initRegisterPage() {
  const form = document.getElementById("register-form");
  const submitBtn = document.getElementById("register-submit-btn");
  const defaultBtnHtml = submitBtn ? submitBtn.innerHTML : "";

  onAuthStateChanged(auth, (user) => {
    if (user) {
      window.location.replace("dashboard.html");
    }
  });

  if (!form) return;

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    setFormAlert("register-error-box", "");

    const name = (document.getElementById("register-name")?.value || "").trim();
    const email = (document.getElementById("register-email")?.value || "").trim();
    const password = document.getElementById("register-password")?.value || "";
    const confirmPassword = document.getElementById("register-confirm-password")?.value || "";

    if (!name) {
      setFormAlert("register-error-box", "Please enter your full name.");
      return;
    }
    if (!email) {
      setFormAlert("register-error-box", "Please enter a valid email address.");
      return;
    }
    if (password.length < 6) {
      setFormAlert("register-error-box", "Password must be at least 6 characters long.");
      return;
    }
    if (password !== confirmPassword) {
      setFormAlert("register-error-box", "Passwords do not match.");
      return;
    }

    setButtonLoading(submitBtn, true, defaultBtnHtml, "Creating account...");

    try {
      await setPersistence(auth, browserLocalPersistence);
      const cred = await createUserWithEmailAndPassword(auth, email, password);
      await updateProfile(cred.user, { displayName: name });

      // Persist user record in Firestore `users` collection (non-blocking if rules aren't deployed yet)
      try {
        await setDoc(
          doc(db, "users", cred.user.uid),
          {
            userId: cred.user.uid,
            name,
            email: cred.user.email,
            createdAt: serverTimestamp()
          },
          { merge: true }
        );
      } catch (firestoreErr) {
        console.warn("User profile Firestore sync deferred:", firestoreErr?.code || firestoreErr);
      }

      setFormAlert("register-error-box", "Account created. Opening GridSense AI dashboard...", false);
      window.location.replace("dashboard.html");
    } catch (error) {
      setFormAlert("register-error-box", formatAuthError(error), true);
      setButtonLoading(submitBtn, false, defaultBtnHtml, "");
    }
  });
}

/**
 * Protected dashboard auth guard.
 * Redirects unauthenticated visitors to login.html and populates user info once signed in.
 */
export function initDashboardAuthGuard(onAuthenticated) {
  const authGate = document.getElementById("auth-gate-overlay");
  const appShell = document.getElementById("protected-app-shell");

  onAuthStateChanged(auth, async (user) => {
    if (!user) {
      window.location.replace("login.html");
      return;
    }

    // Populate authenticated user's profile in the UI
    const displayName = user.displayName || user.email?.split("@")[0] || "Operator";
    const email = user.email || "";
    const initials = getInitials(displayName, email);

    const avatarEl = document.getElementById("user-avatar-initials");
    const nameEl = document.getElementById("user-profile-name");
    const emailEl = document.getElementById("user-profile-email");
    const uidEl = document.getElementById("user-profile-uid");
    const accountNameEl = document.getElementById("account-settings-name");
    const accountEmailEl = document.getElementById("account-settings-email");
    const accountUidEl = document.getElementById("account-settings-uid");

    if (avatarEl) avatarEl.textContent = initials;
    if (nameEl) nameEl.textContent = displayName;
    if (emailEl) emailEl.textContent = email;
    if (uidEl) uidEl.textContent = `UID: ${user.uid.slice(0, 12)}...`;
    if (accountNameEl) accountNameEl.textContent = displayName;
    if (accountEmailEl) accountEmailEl.textContent = email;
    if (accountUidEl) accountUidEl.textContent = user.uid;

    // Reveal dashboard shell
    if (authGate) authGate.classList.add("hidden");
    if (appShell) appShell.classList.remove("hidden");

    if (typeof onAuthenticated === "function") {
      onAuthenticated(user);
    }
  });
}

/**
 * Sign out current user and return to login page.
 */
export async function handleLogout() {
  try {
    await signOut(auth);
    window.location.replace("login.html");
  } catch (error) {
    console.error("Logout failed:", error);
    if (typeof window.showToast === "function") {
      window.showToast("Sign Out Error", formatAuthError(error), "error");
    }
  }
}

/**
 * Retrieve fresh Firebase ID token for authenticated FastAPI requests.
 */
export async function getCurrentUserToken() {
  const user = auth.currentUser;
  if (!user) return null;
  return user.getIdToken();
}
