import { render, screen } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";

// Mock next/navigation
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
  usePathname: () => "/",
}));

// Mock next/link
vi.mock("next/link", () => ({
  default: ({ children, href }: { children: React.ReactNode; href: string }) => (
    <a href={href}>{children}</a>
  ),
}));

// Mock auth context
const mockUseAuth = vi.fn();
vi.mock("@/contexts/auth-context", () => ({
  useAuth: () => mockUseAuth(),
}));

import LoginPage from "@/app/(auth)/login/page";
import RegisterPage from "@/app/(auth)/register/page";

describe("LoginPage", () => {
  beforeEach(() => {
    mockUseAuth.mockReturnValue({
      login: vi.fn(),
      user: null,
      token: null,
      isLoading: false,
      isAuthenticated: false,
    });
  });

  it("renders login form with email and password fields", () => {
    render(<LoginPage />);
    expect(screen.getByLabelText(/email/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /sign in/i })).toBeInTheDocument();
  });

  it("renders link to register page", () => {
    render(<LoginPage />);
    expect(screen.getByText(/register/i)).toBeInTheDocument();
  });

  it("renders SOPBrain Ops branding", () => {
    render(<LoginPage />);
    expect(screen.getByText(/sopbrain ops/i)).toBeInTheDocument();
  });
});

describe("RegisterPage", () => {
  beforeEach(() => {
    mockUseAuth.mockReturnValue({
      register: vi.fn(),
      user: null,
      token: null,
      isLoading: false,
      isAuthenticated: false,
    });
  });

  it("renders registration form with name, email, password fields", () => {
    render(<RegisterPage />);
    expect(screen.getByLabelText(/full name/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/email/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument();
  });

  it("renders tabs for create org and join existing", () => {
    render(<RegisterPage />);
    expect(screen.getByText(/create organization/i)).toBeInTheDocument();
    expect(screen.getByText(/join existing/i)).toBeInTheDocument();
  });

  it("renders create account button", () => {
    render(<RegisterPage />);
    expect(screen.getByRole("button", { name: /create account/i })).toBeInTheDocument();
  });

  it("renders link to login page", () => {
    render(<RegisterPage />);
    expect(screen.getByText(/sign in/i)).toBeInTheDocument();
  });
});
