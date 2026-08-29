import Link from "next/link";
import { ArrowLeft, FileText, AlertTriangle, ShieldCheck, Mail } from "lucide-react";
import Navbar from "@/components/Navbar";
import Footer from "@/components/Footer";
import { APP_CONFIG } from "@/lib/config";

export const metadata = {
  title: "Terms of Service — Lashara AI Companion",
  description: "Read the Terms of Service for using Lashara AI Companion mobile application and services.",
};

export default function TermsPage() {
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
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-accent-violet/10 border border-accent-violet/20 text-xs font-semibold text-accent-violetLight">
            <FileText className="w-3.5 h-3.5" />
            <span>User Agreement</span>
          </div>

          <h1 className="font-display text-3xl sm:text-5xl font-extrabold text-white tracking-tight">
            Terms of Service
          </h1>

          <p className="text-xs text-muted-soft">
            Last Updated: August 2026 • Governs Lashara Android App (<code className="text-white">com.lashara.ai</code>) and Services
          </p>
        </div>

        {/* Content Body */}
        <div className="space-y-10 pt-10 text-xs sm:text-sm text-muted leading-relaxed">
          
          {/* Section 1 */}
          <section className="space-y-3">
            <h2 className="font-display text-lg font-bold text-white flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-accent-violet" />
              1. Acceptance of Terms
            </h2>
            <p>
              By downloading, installing, accessing, or using the <strong>Lashara</strong> mobile application or related services, you agree to be bound by these Terms of Service. If you do not agree to these terms, do not install or use the app.
            </p>
          </section>

          {/* Section 2 */}
          <section className="space-y-3">
            <h2 className="font-display text-lg font-bold text-white flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-accent-violet" />
              2. Nature of the AI Service (Entertainment & Fiction Disclaimer)
            </h2>
            <div className="p-4 rounded-2xl bg-[#131122] border border-accent-violet/30 space-y-2">
              <div className="flex items-center gap-2 text-xs font-bold text-accent-violetLight">
                <AlertTriangle className="w-4 h-4 text-amber-400" />
                <span>AI-Generated Fictional Content</span>
              </div>
              <p className="text-xs text-muted-soft">
                All companion characters on Lashara are powered by artificial intelligence and are designed strictly for <strong>entertainment, creative roleplay, and emotional comfort</strong>. Characters are not real human beings, licensed medical professionals, psychologists, lawyers, or financial advisors. You must never rely on dialogue from an AI companion for emergency medical or psychiatric decisions.
              </p>
            </div>
          </section>

          {/* Section 3 */}
          <section className="space-y-3">
            <h2 className="font-display text-lg font-bold text-white flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-accent-violet" />
              3. Age & Account Eligibility
            </h2>
            <p>
              You must be at least 13 years of age (or the minimum legal age in your jurisdiction) to use Lashara. You agree to maintain the security of your login credentials and accept responsibility for all activity occurring under your account.
            </p>
          </section>

          {/* Section 4 */}
          <section className="space-y-3">
            <h2 className="font-display text-lg font-bold text-white flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-accent-violet" />
              4. Free Tier & VIP Subscriptions
            </h2>
            <ul className="list-disc pl-5 space-y-1.5 text-muted-soft">
              <li><strong className="text-white">Free Messages:</strong> Users receive 50 free messages every 24 hours (resetting at 00:00 UTC) plus optional rewarded video bonuses (+15 msgs/day).</li>
              <li><strong className="text-white">VIP Subscriptions:</strong> Billed through Google Play In-App Billing. Subscriptions auto-renew unless cancelled at least 24 hours before the end of the billing period in your Google Play subscription settings.</li>
              <li><strong className="text-white">Refunds:</strong> All purchases and refund requests are governed by Google Play Store refund policies.</li>
            </ul>
          </section>

          {/* Section 5 */}
          <section className="space-y-3">
            <h2 className="font-display text-lg font-bold text-white flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-accent-violet" />
              5. Prohibited Conduct
            </h2>
            <p>You agree not to:</p>
            <ul className="list-disc pl-5 space-y-1.5 text-muted-soft">
              <li>Attempt to reverse-engineer, decompile, or extract proprietary character prompts, system preambles, or backend APIs.</li>
              <li>Use automated scripts, bots, or unauthorized scrapers against our servers.</li>
              <li>Generate illegal, non-consensual, or malicious content through the AI interface.</li>
            </ul>
          </section>

          {/* Section 6 */}
          <section className="space-y-3">
            <h2 className="font-display text-lg font-bold text-white flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-accent-violet" />
              6. Intellectual Property
            </h2>
            <p>
              The Lashara app design, companion identities, original artwork, branding, and proprietary backend logic are the intellectual property of Lashara.
            </p>
          </section>

          {/* Section 7 */}
          <section className="space-y-3">
            <h2 className="font-display text-lg font-bold text-white flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-accent-violet" />
              7. Contact Information
            </h2>
            <p>
              For legal inquiries or questions regarding these terms, please contact us at <a href={`mailto:${APP_CONFIG.supportEmail}`} className="text-primary hover:underline">{APP_CONFIG.supportEmail}</a>.
            </p>
          </section>

        </div>
      </div>

      <Footer />
    </main>
  );
}
