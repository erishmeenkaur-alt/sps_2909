import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Wheat, Building2, Globe, Mail, Lock, ArrowLeft, KeyRound } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { toast } from "sonner";
import axios from "axios";
import { useLanguage } from "../LanguageContext";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export const Login = () => {
  const navigate = useNavigate();
  const { language, setLanguage, t, languages } = useLanguage();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [warehouse, setWarehouse] = useState("");
  const [warehouses, setWarehouses] = useState([]);
  const [loading, setLoading] = useState(false);
  const [fetchingWarehouses, setFetchingWarehouses] = useState(false);
  
  // Forgot Password States
  const [showForgotPassword, setShowForgotPassword] = useState(false);
  const [forgotEmail, setForgotEmail] = useState("");
  const [resetCode, setResetCode] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [forgotStep, setForgotStep] = useState(1); // 1: email, 2: code + password
  const [sendingCode, setSendingCode] = useState(false);

  // Fetch warehouses when email is entered
  const fetchUserWarehouses = async (userEmail) => {
    if (!userEmail) return;
    
    setFetchingWarehouses(true);
    try {
      const response = await axios.get(`${API}/auth/user-warehouses/${encodeURIComponent(userEmail)}`);
      setWarehouses(response.data);
      // Auto-select first warehouse if available
      if (response.data.length > 0) {
        setWarehouse(response.data[0]);
      }
    } catch (error) {
      console.error("Error fetching warehouses:", error);
      setWarehouses(['Main Warehouse']);
      setWarehouse('Main Warehouse');
    } finally {
      setFetchingWarehouses(false);
    }
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    
    if (!warehouse) {
      toast.error(t('login.warehouse') + " - Required");
      return;
    }
    
    setLoading(true);
    
    try {
      const response = await axios.post(
        `${API}/auth/login?email=${encodeURIComponent(email)}&password=${encodeURIComponent(password)}&warehouse=${encodeURIComponent(warehouse)}`,
        {},
        { withCredentials: true }
      );
      
      toast.success("Login successful!");
      navigate("/dashboard", { state: { user: response.data.user, warehouse: response.data.warehouse } });
    } catch (error) {
      toast.error(error.response?.data?.detail || "Login failed");
    } finally {
      setLoading(false);
    }
  };

  const handleGoogleLogin = () => {
    const redirectUrl = window.location.origin + '/dashboard';
    window.location.href = `https://auth.emergentagent.com/?redirect=${encodeURIComponent(redirectUrl)}`;
  };

  // Forgot Password Handlers
  const handleSendResetCode = async (e) => {
    e.preventDefault();
    if (!forgotEmail) {
      toast.error("Please enter your email");
      return;
    }
    
    setSendingCode(true);
    try {
      await axios.post(`${API}/auth/forgot-password`, { email: forgotEmail });
      toast.success("Reset code sent! Check your email.");
      setForgotStep(2);
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to send reset code");
    } finally {
      setSendingCode(false);
    }
  };

  const handleResetPassword = async (e) => {
    e.preventDefault();
    if (!resetCode || !newPassword || !confirmPassword) {
      toast.error("Please fill all fields");
      return;
    }
    
    if (newPassword !== confirmPassword) {
      toast.error("Passwords do not match");
      return;
    }
    
    if (newPassword.length < 6) {
      toast.error("Password must be at least 6 characters");
      return;
    }
    
    setSendingCode(true);
    try {
      await axios.post(`${API}/auth/verify-reset-code`, {
        email: forgotEmail,
        code: resetCode,
        new_password: newPassword
      });
      toast.success("Password reset successfully! Please login.");
      setShowForgotPassword(false);
      setForgotStep(1);
      setForgotEmail("");
      setResetCode("");
      setNewPassword("");
      setConfirmPassword("");
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to reset password");
    } finally {
      setSendingCode(false);
    }
  };

  // Forgot Password UI
  if (showForgotPassword) {
    return (
      <div className="min-h-screen bg-stone-50 flex items-center justify-center p-6">
        {/* Language Selector - Top Right */}
        <div className="absolute top-4 right-4">
          <Select value={language} onValueChange={setLanguage}>
            <SelectTrigger className="w-40 bg-white">
              <Globe className="w-4 h-4 mr-2" />
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {languages.map((lang) => (
                <SelectItem key={lang.code} value={lang.code}>
                  {lang.nativeName}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <Card className="w-full max-w-md">
          <CardHeader className="text-center">
            <div className="flex justify-center mb-4">
              <div className="w-16 h-16 bg-amber-100 rounded-full flex items-center justify-center">
                <KeyRound className="w-8 h-8 text-amber-600" />
              </div>
            </div>
            <CardTitle className="text-2xl font-outfit font-bold text-stone-900">
              {forgotStep === 1 ? t('login.forgotPassword') : "Reset Password"}
            </CardTitle>
            <CardDescription className="text-sm mt-1">
              {forgotStep === 1 
                ? "Enter your email to receive a reset code" 
                : "Enter the code sent to your email"
              }
            </CardDescription>
          </CardHeader>
          <CardContent>
            {forgotStep === 1 ? (
              <form onSubmit={handleSendResetCode} className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="forgot-email">{t('login.email')}</Label>
                  <div className="relative">
                    <Mail className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-stone-400" />
                    <Input
                      id="forgot-email"
                      type="email"
                      value={forgotEmail}
                      onChange={(e) => setForgotEmail(e.target.value)}
                      placeholder="Enter your email"
                      className="pl-10"
                      required
                      data-testid="forgot-email-input"
                    />
                  </div>
                </div>
                <Button
                  type="submit"
                  className="w-full bg-amber-600 text-white hover:bg-amber-700"
                  disabled={sendingCode}
                  data-testid="send-reset-code-btn"
                >
                  {sendingCode ? t('common.loading') : "Send Reset Code"}
                </Button>
              </form>
            ) : (
              <form onSubmit={handleResetPassword} className="space-y-4">
                <div className="p-3 bg-lime-50 border border-lime-200 rounded-lg text-sm text-lime-700 mb-4">
                  Code sent to: <strong>{forgotEmail}</strong>
                </div>
                <div className="space-y-2">
                  <Label htmlFor="reset-code">Reset Code (6 digits)</Label>
                  <Input
                    id="reset-code"
                    type="text"
                    value={resetCode}
                    onChange={(e) => setResetCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                    placeholder="Enter 6-digit code"
                    maxLength={6}
                    className="text-center text-2xl tracking-widest"
                    required
                    data-testid="reset-code-input"
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="new-password">New Password</Label>
                  <div className="relative">
                    <Lock className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-stone-400" />
                    <Input
                      id="new-password"
                      type="password"
                      value={newPassword}
                      onChange={(e) => setNewPassword(e.target.value)}
                      placeholder="Enter new password"
                      className="pl-10"
                      required
                      data-testid="new-password-input"
                    />
                  </div>
                </div>
                <div className="space-y-2">
                  <Label htmlFor="confirm-password">Confirm Password</Label>
                  <div className="relative">
                    <Lock className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-stone-400" />
                    <Input
                      id="confirm-password"
                      type="password"
                      value={confirmPassword}
                      onChange={(e) => setConfirmPassword(e.target.value)}
                      placeholder="Confirm new password"
                      className="pl-10"
                      required
                      data-testid="confirm-password-input"
                    />
                  </div>
                </div>
                <Button
                  type="submit"
                  className="w-full bg-lime-700 text-white hover:bg-lime-800"
                  disabled={sendingCode}
                  data-testid="reset-password-btn"
                >
                  {sendingCode ? t('common.loading') : "Reset Password"}
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  className="w-full"
                  onClick={() => setForgotStep(1)}
                >
                  Resend Code
                </Button>
              </form>
            )}
            
            <div className="mt-6 text-center">
              <Button
                type="button"
                variant="ghost"
                onClick={() => {
                  setShowForgotPassword(false);
                  setForgotStep(1);
                }}
                className="text-stone-600"
                data-testid="back-to-login-btn"
              >
                <ArrowLeft className="w-4 h-4 mr-2" />
                Back to Login
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-stone-50 flex items-center justify-center p-6">
      {/* Language Selector - Top Right */}
      <div className="absolute top-4 right-4">
        <Select value={language} onValueChange={setLanguage}>
          <SelectTrigger className="w-40 bg-white">
            <Globe className="w-4 h-4 mr-2" />
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {languages.map((lang) => (
              <SelectItem key={lang.code} value={lang.code}>
                {lang.nativeName}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <Card className="w-full max-w-md">
        <CardHeader className="text-center">
          <div className="flex justify-center mb-4">
            <img src="/logo.jpeg" alt="SPS Groups Logo" className="h-24 w-auto" />
          </div>
          <CardTitle className="text-3xl font-outfit font-bold text-stone-900">
            SPS GROUPS
          </CardTitle>
          <CardDescription className="text-base mt-2">Inventory Management System</CardDescription>
          <CardDescription className="text-sm mt-1">{t('login.subtitle')}</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleLogin} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="email">{t('login.email')}</Label>
              <Input
                id="email"
                type="text"
                value={email}
                onChange={(e) => {
                  setEmail(e.target.value);
                  if (e.target.value) {
                    fetchUserWarehouses(e.target.value);
                  }
                }}
                onBlur={() => email && fetchUserWarehouses(email)}
                placeholder={t('login.email')}
                required
                data-testid="login-email"
              />
            </div>
            <div className="space-y-2">
              <div className="flex justify-between items-center">
                <Label htmlFor="password">{t('login.password')}</Label>
                <Button
                  type="button"
                  variant="link"
                  className="text-xs text-lime-700 p-0 h-auto"
                  onClick={() => setShowForgotPassword(true)}
                  data-testid="forgot-password-link"
                >
                  {t('login.forgotPassword')}
                </Button>
              </div>
              <Input
                id="password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder={t('login.password')}
                required
                data-testid="login-password"
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="warehouse">{t('login.warehouse')} *</Label>
              <Select 
                value={warehouse} 
                onValueChange={setWarehouse}
                disabled={fetchingWarehouses || warehouses.length === 0}
              >
                <SelectTrigger data-testid="warehouse-select" className="flex items-center gap-2">
                  <Building2 className="w-4 h-4 text-stone-500" />
                  <SelectValue placeholder={fetchingWarehouses ? t('common.loading') : t('login.warehouse')} />
                </SelectTrigger>
                <SelectContent>
                  {warehouses.map((wh) => (
                    <SelectItem key={wh} value={wh}>{wh}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <p className="text-xs text-stone-500">{t('login.warehouse')}</p>
            </div>
            <Button
              type="submit"
              className="w-full bg-lime-700 text-white hover:bg-lime-800"
              disabled={loading || !warehouse}
              data-testid="login-submit"
            >
              {loading ? t('common.loading') : t('login.signIn')}
            </Button>
          </form>
          
          <div className="relative my-6">
            <div className="absolute inset-0 flex items-center">
              <span className="w-full border-t border-stone-200" />
            </div>
            <div className="relative flex justify-center text-xs uppercase">
              <span className="bg-white px-2 text-stone-500">Or continue with</span>
            </div>
          </div>
          
          <Button
            type="button"
            variant="outline"
            className="w-full"
            onClick={handleGoogleLogin}
            data-testid="google-login"
          >
            <svg className="w-5 h-5 mr-2" viewBox="0 0 24 24">
              <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
              <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
              <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"/>
              <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/>
            </svg>
            Sign in with Google
          </Button>
        </CardContent>
      </Card>
    </div>
  );
};

export default Login;