"use client";

import { useAuth } from "@/contexts/auth-context";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

export default function DashboardPage() {
  const { user } = useAuth();

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Dashboard</h1>
        <p className="text-gray-500 mt-1">
          Welcome back, {user?.full_name}
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Organization</CardTitle>
            <CardDescription>Your workspace</CardDescription>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-semibold">
              {user?.organization_name || "—"}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Your Role</CardTitle>
            <CardDescription>Access level</CardDescription>
          </CardHeader>
          <CardContent>
            <Badge
              variant="secondary"
              className="text-lg px-3 py-1 capitalize"
            >
              {user?.role || "—"}
            </Badge>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-lg">SOPs</CardTitle>
            <CardDescription>Knowledge base status</CardDescription>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-semibold text-gray-400">
              Coming in Phase 2
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Role-specific sections */}
      {user?.role === "admin" && (
        <Card>
          <CardHeader>
            <CardTitle>Admin Overview</CardTitle>
            <CardDescription>
              Manage your organization, users, and SOPs
            </CardDescription>
          </CardHeader>
          <CardContent className="text-gray-500">
            <p>
              As an admin, you can manage users, upload SOPs, and configure
              organization settings. Full functionality will be available after
              Phase 2.
            </p>
          </CardContent>
        </Card>
      )}

      {user?.role === "supervisor" && (
        <Card>
          <CardHeader>
            <CardTitle>Supervisor Overview</CardTitle>
            <CardDescription>
              Monitor operations and review escalations
            </CardDescription>
          </CardHeader>
          <CardContent className="text-gray-500">
            <p>
              As a supervisor, you&apos;ll be able to view the escalation queue,
              review checklist completions, and monitor operator activity. Coming
              in Phase 3 &amp; 4.
            </p>
          </CardContent>
        </Card>
      )}

      {user?.role === "operator" && (
        <Card>
          <CardHeader>
            <CardTitle>Operator Overview</CardTitle>
            <CardDescription>
              Execute checklists and ask operational questions
            </CardDescription>
          </CardHeader>
          <CardContent className="text-gray-500">
            <p>
              As an operator, you&apos;ll be able to execute SOP checklists and
              ask the AI assistant operational questions. Coming in Phase 3
              &amp; 4.
            </p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
