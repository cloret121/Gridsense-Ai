// Firebase Web SDK v10 initialization (Client public config only — never store service credentials here)
import { initializeApp } from "https://www.gstatic.com/firebasejs/10.14.1/firebase-app.js";
import {
  getAuth,
  setPersistence,
  browserLocalPersistence,
  browserSessionPersistence,
  onAuthStateChanged,
  signInWithEmailAndPassword,
  createUserWithEmailAndPassword,
  updateProfile,
  signOut
} from "https://www.gstatic.com/firebasejs/10.14.1/firebase-auth.js";
import {
  getFirestore,
  doc,
  setDoc,
  getDoc,
  serverTimestamp
} from "https://www.gstatic.com/firebasejs/10.14.1/firebase-firestore.js";
import { getStorage } from "https://www.gstatic.com/firebasejs/10.14.1/firebase-storage.js";

const firebaseConfig = {
  apiKey: "AIzaSyAW0_7Dd0GceFK_itjVILTh_v1Vh0vUlXA",
  authDomain: "gridsense-ai-16dcc.firebaseapp.com",
  projectId: "gridsense-ai-16dcc",
  storageBucket: "gridsense-ai-16dcc.firebasestorage.app",
  messagingSenderId: "352524161591",
  appId: "1:352524161591:web:7005cb45faee3242a065b2",
  measurementId: "G-N4W8QJT202"
};

const app = initializeApp(firebaseConfig);
const auth = getAuth(app);
const db = getFirestore(app);
const storage = getStorage(app);

// Default to persistent local session across browser restarts
setPersistence(auth, browserLocalPersistence).catch((err) => {
  console.warn("Could not set default auth persistence:", err);
});

export {
  app,
  auth,
  db,
  storage,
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
  getDoc,
  serverTimestamp
};
