import Link from "next/link";
import { ArrowLeft, Shield, Lock, FileText, CheckCircle, Mail } from "lucide-react";
import Navbar from "@/components/Navbar";
import Footer from "@/components/Footer";
import { APP_CONFIG } from "@/lib/config";

export const metadata = {
  title: "Privacy Policy — Lashara AI Companion",
  description: "Learn how Lashara collects, uses, protects, and encrypts your data and conversation logs.",
};

export default function PrivacyPolicyPage() {
  return (
    <main className="min-h-screen bg-[#07070D] text-white flex flex-col selection:bg-primary selection:text-white">
      <Navbar />

      <div className="pt-32 pb-24 max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 w-full">
        {/* Back Link */}
        <Link
          href="/"
          className="inline-flex items-center gap-2 text-xs font-semibold text-muted hover:text-primary transition-colors mb-8 p-1"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Home</span>
        </Link>

        {/* Header */}
        <div className="space-y-4 pb-8 border-b border-white/10">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-primary/10 border border-primary/20 text-xs font-semibold text-primary">
            <Shield className="w-3.5 h-3.5" />
            <span>Legal Disclosures</span>
          </div>

          <h1 className="font-display text-3xl sm:text-5xl font-extrabold text-white tracking-tight">
            Privacy Policy
          </h1>

          <p className="text-xs text-muted-soft">
            Last Updated: August 2026 • Effective for Lashara Android App (<code className="text-white">com.lashara.ai</code>) and Services
          </p>
        </div>

        {/* Content Body */}
        <div className="space-y-10 pt-10 text-xs sm:text-sm text-muted leading-relaxed">
          
          {/* Section 1 */}
          <section className="space-y-3">
            <h2 className="font-display text-lg font-bold text-white flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-primary" />
              1. Introduction
            </h2>
            <p>
              Welcome to <strong>Lashara</strong> (&quot;we,&quot; &quot;our,&quot; or &quot;us&quot;). We respect your privacy and are committed to protecting the personal data of our users. This Privacy Policy explains how our mobile application, backend API, and associated web services collect, store, process, and protect your information when you interact with our AI companions.
            </p>
          </section>

          {/* Section 2 */}
          <section className="space-y-3">
            <h2 className="font-display text-lg font-bold text-white flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-primary" />
              2. Information We Collect
            </h2>
            <p>We only collect the minimal information necessary to deliver high-quality, personalized AI companion experiences:</p>
            <ul className="list-disc pl-5 space-y-1.5 text-muted-soft">
              <li><strong className="text-white">Account Information:</strong> Username, email address, password hash (encrypted via bcrypt), and optional avatar profile when you register an account.</li>
              <li><strong className="text-white">Conversation History:</strong> Messages exchanged with AI companions to maintain conversation continuity and context memory.</li>
              <li><strong className="text-white">Device & Technical Telemetry:</strong> Device UUID (RFC 4122 generated identifier for guest session recovery), app version, operating system, and crash logs.</li>
              <li><strong className="text-white">Subscription & Purchase Data:</strong> Transaction IDs and entitlement status processed securely through Google Play and RevenueCat. We never store credit card numbers.</li>
            </ul>
          </section>

          {/* Section 3 */}
          <section className="space-y-3">
            <h2 className="font-display text-lg font-bold text-white flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-primary" />
              3. AI Generation & Privacy Boundaries
            </h2>
            <p>
              Lashara utilizes state-of-the-art Large Language Models (including Google Gemini and OpenAI GPT models) hosted strictly via enterprise API gateways. 
            </p>
            <div className="p-4 rounded-2xl bg-surface-card border border-white/10 space-y-2">
              <div className="flex items-center gap-2 text-xs font-semibold text-emerald-400">
                <CheckCircle className="w-4 h-4" />
                <span>Zero AI Training on Private Chats</span>
              </div>
              <p className="text-xs text-muted-soft">
                Your private conversations are processed purely in real-time for response streaming and are <strong>never used to train public foundational AI models</strong> without your explicit consent.
              </p>
            </div>
          </section>

          {/* Section 4 */}
          <section className="space-y-3">
            <h2 className="font-display text-lg font-bold text-white flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-primary" />
              4. Third-Party Service Providers
            </h2>
            <p>We work with trusted third-party infrastructure providers:</p>
            <ul className="list-disc pl-5 space-y-1.5 text-muted-soft">
              <li><strong className="text-white">Google Play Billing:</strong> In-app purchases and VIP subscriptions.</li>
              <li><strong className="text-white">RevenueCat:</strong> Subscription receipt validation and entitlement management.</li>
              <li><strong className="text-white">Google AdMob:</strong> Opt-in rewarded video energy ads (+15 bonus messages).</li>
              <li><strong className="text-white">Firebase Cloud Messaging (FCM):</strong> Companion check-in notifications (can be disabled in app settings).</li>
            </ul>
          </section>

          {/* Section 5 */}
          <section className="space-y-3">
            <h2 className="font-display text-lg font-bold text-white flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-primary" />
              5. Data Security & Storage
            </h2>
            <p>
              All network communications are encrypted via Transport Layer Security (HTTPS / WSS). Auth credentials on Android are protected by the hardware-backed Android Keystore.
            </p>
          </section>

          {/* Section 6 */}
          <section className="space-y-3">
            <h2 className="font-display text-lg font-bold text-white flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-primary" />
              6. Your Rights & Data Deletion
            </h2>
            <p>
              You maintain full ownership of your data. You may request immediate deletion of your account and all associated message history at any time directly through the mobile app settings or by contacting our support team at <a href={`mailto:${APP_CONFIG.supportEmail}`} className="text-primary hover:underline">{APP_CONFIG.supportEmail}</a>.
            </p>
          </section>

          {/* Section 7 */}
          <section className="space-y-3">
            <h2 className="font-display text-lg font-bold text-white flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-primary" />
              7. Contact Us
            </h2>
            <p>
              If you have any questions regarding this Privacy Policy, please email us at <a href={`mailto:${APP_CONFIG.supportEmail}`} className="text-primary hover:underline">{APP_CONFIG.supportEmail}</a>.
            </p>
          </section>

        </div>
      </div>

      <Footer />
    </main>
  );
}
