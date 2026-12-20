
import React from "react";
import { BrowserRouter, Routes, Route } from "react-router-dom";

import Home from "./pages/Home";
import Login from "./pages/Login";
import Register from "./pages/Register";
import Dashboard from "./pages/Dashboard";

import "./App.css";
import {LanguageProvider} from "./lib/i18n";
import AccessibilityTools from "./components/AccessibilityTools";

function App() {
  return (
    <LanguageProvider><BrowserRouter>
      <AccessibilityTools/>
      <div id="main-content" tabIndex={-1}>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/dashboard" element={<Dashboard />} />
      </Routes>
    </div></BrowserRouter></LanguageProvider>
  );
}

export default App;
