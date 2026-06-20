import React from "react";
import { Navigate } from "react-router-dom";
import { getAdminToken } from "@/lib/api";

export default function ProtectedRoute({ children }) {
  if (!getAdminToken()) {
    return <Navigate to="/login" replace />;
  }
  return children;
}
