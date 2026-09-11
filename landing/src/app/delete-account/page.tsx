import Link from "next/link";
import {
  ArrowLeft,
  Trash2,
  ShieldAlert,
  User,
  ArrowDownCircle,
  AlertOctagon,
  Clock,
  RotateCcw,
  Mail,
  CheckCircle2,
  XCircle,
  CreditCard,
  HelpCircle,
  ExternalLink,
} from "lucide-react";
import Navbar from "@/components/Navbar";
import Footer from "@/components/Footer";
import { APP_CONFIG } from "@/lib/config";

export const metadata = {
  title: "Account Deletion Instructions — Lashara AI Companion",
  description:
    "Learn how to delete your Lashara account, wipe your conversation logs, and understand our 30-day grace period in compliance with Google Play Store policies.",
};

const STEPS = [
  {
    step: "01",
    title: "Open App & Go to Profile",
    description:
      "Launch the Lashara app on your Android device. Tap the 'Profile' tab located on the bottom navigation bar.",
    badge: "Navigation",
    visual: (
      <div className="p-3 rounded-xl bg-surface-card/80 border border-white/10 flex items-center justify-around text-xs font-mono text-muted">
        <span className="opacity-40">💬 Chats</span>
        <span className="opacity-40">✨ Discover</span>
        <span className="text-primary font-bold px-2.5 py-1 rounded-lg bg-primary/10 border border-primary/25 flex items-center gap-1.5 shadow-[0_0_12px_rgba(255,94,142,0.25)]">
          <User className="w-3.5 h-3.5" />
          Profile
        </span>
      </div>
    ),
  },
  {
    step: "02",
    title: "Scroll Down to the Bottom",
    description:
      "On the Profile screen, scroll past your avatar, email, and preferences down to the 'Account & Danger Zone' section at the very bottom.",
    badge: "Profile Settings",
    visual: (
      <div className="p-3 rounded-xl bg-surface-card/80 border border-white/10 space-y-2 text-xs">
        <div className="h-3 w-3/4 rounded bg-white/5 animate-pulse" />
        <div className="h-3 w-1/2 rounded bg-white/5 animate-pulse" />
        <div className="flex items-center justify-center gap-1.5 text-muted-soft text-[11px] pt-1">
          <ArrowDownCircle className="w-3.5 h-3.5 text-accent-violetLight animate-bounce" />
          <span>Scroll down to bottom</span>
        </div>
      </div>
    ),
  },
  {
    step: "03",
    title: "Tap 'Delete Account'",
    description:
      "Look for the red 'Delete Account' button located at the bottom of the screen. Tap it to initiate the deletion workflow.",
    badge: "Action",
    visual: (
      <div className="p-3 rounded-xl bg-surface-card/80 border border-rose-500/20 flex items-center justify-center">
        <div className="px-4 py-2 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-400 font-bold text-xs flex items-center gap-2 shadow-[0_0_15px_rgba(244,63,94,0.2)]">
          <Trash2 className="w-3.5 h-3.5" />
          <span>Delete Account</span>
        </div>
      </div>
    ),
  },
  {
    step: "04",
    title: "Confirm & Schedule Deletion",
    description:
      "A confirmation dialog will appear explaining the 30-day grace period. Confirm your choice to immediately log out and deactivate your account.",
    badge: "Confirmation",
    visual: (
      <div className="p-3 rounded-xl bg-surface-card/80 border border-white/10 space-y-2 text-center text-xs">
        <p className="text-[11px] text-muted-soft font-mono">⚠️ Are you sure you want to delete?</p>
        <div className="flex items-center justify-center gap-2 pt-1">
          <span className="px-2.5 py-1 rounded-lg bg-white/5 border border-white/10 text-muted text-[11px]">Cancel</span>
          <span className="px-2.5 py-1 rounded-lg bg-rose-600 text-white font-bold text-[11px] shadow-sm">Yes, Delete</span>
        </div>
      </div>
    ),
  },
];

const DATA_DELETED = [
  "Account profile (email address, username, avatar photo, password hash)",
  "All AI conversation histories and token dialogue logs",
  "Character context memories and emotional state records",
  "Device push notification tokens (Firebase FCM)",
  "User character favorites and daily bonus streaks",
];

const DATA_RETAINED = [
  "Anonymized financial transaction records (Google Play order IDs, purchase timestamps) solely as required by statutory accounting, tax, and anti-fraud regulations.",
];

export default function AccountDeletionPage() {
  const mailtoUrl = `mailto:${APP_CONFIG.supportEmail}?subject=${encodeURIComponent(
    "Lashara Account Deletion Request"
  )}&body=${encodeURIComponent(
    "Hello Lashara Support Team,\n\nI would like to request the permanent deletion of my Lashara account and all associated personal data.\n\nRegistered Email Address: \nUsername (optional): \nReason (optional): \n\nThank you."
  )}`;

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
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-rose-500/10 border border-rose-500/20 text-xs font-semibold text-rose-400">
            <Trash2 className="w-3.5 h-3.5" />
            <span>Account & Data Deletion</span>
          </div>

          <h1 className="font-display text-3xl sm:text-5xl font-extrabold text-white tracking-tight">
            How to Delete Your Lashara Account
          </h1>

          <p className="text-sm sm:text-base text-muted max-w-2xl leading-relaxed">
            At Lashara, you maintain complete ownership of your personal data and AI companion chats. Follow the step-by-step guide below to delete your account directly in the mobile app, or submit an email deletion request.
          </p>

          <p className="text-xs text-muted-soft">
            Compliant with Google Play Data Safety Requirements • App: <code className="text-white font-mono">com.lashara.ai</code>
          </p>
        </div>

        {/* Important Notice Banner */}
        <div className="my-10 p-5 rounded-2xl bg-gradient-to-r from-rose-950/40 via-surface-card to-surface-card border border-rose-500/25 space-y-3">
          <div className="flex items-center gap-2 text-sm font-bold text-rose-300">
            <ShieldAlert className="w-5 h-5 text-rose-400" />
            <span>Instant Deactivation & 30-Day Safety Grace Period</span>
          </div>
          <p className="text-xs sm:text-sm text-muted leading-relaxed">
            When you initiate account deletion, your account is immediately deactivated and inaccessible. We hold your data in a secure <strong>30-day grace period</strong> before irreversible database purging. If you change your mind, simply log in within 30 days to restore your account.
          </p>
        </div>

        {/* Step-by-Step Instructions */}
        <section className="space-y-6 pt-4">
          <div className="space-y-1">
            <h2 className="font-display text-xl sm:text-2xl font-bold text-white flex items-center gap-2">
              <span className="w-2.5 h-2.5 rounded-full bg-primary" />
              In-App Deletion Steps (Recommended)
            </h2>
            <p className="text-xs sm:text-sm text-muted">
              You can delete your account directly from your Android phone in just 4 simple steps:
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
            {STEPS.map((item) => (
              <div
                key={item.step}
                className="p-5 rounded-2xl bg-surface-card border border-white/10 hover:border-primary/30 transition-all flex flex-col justify-between space-y-4"
              >
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-mono font-bold text-primary px-2 py-0.5 rounded bg-primary/10 border border-primary/20">
                      STEP {item.step}
                    </span>
                    <span className="text-[11px] text-muted-soft font-semibold">{item.badge}</span>
                  </div>
                  <h3 className="font-display text-base font-bold text-white">{item.title}</h3>
                  <p className="text-xs text-muted leading-relaxed">{item.description}</p>
                </div>

                <div className="pt-2">{item.visual}</div>
              </div>
            ))}
          </div>
        </section>

        {/* 30-Day Grace Period Card */}
        <section className="mt-12 p-6 rounded-2xl bg-surface-card border border-accent-violet/30 space-y-4">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-accent-violet/10 border border-accent-violet/25 flex items-center justify-center text-accent-violetLight">
              <Clock className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-display text-base sm:text-lg font-bold text-white">
                Understanding the 30-Day Grace Period
              </h3>
              <p className="text-xs text-muted-soft">Safe account recovery window</p>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2 text-xs">
            <div className="p-4 rounded-xl bg-surface-base border border-white/5 space-y-2">
              <div className="flex items-center gap-2 font-bold text-emerald-400">
                <RotateCcw className="w-4 h-4" />
                <span>Changed Your Mind? (Days 1–30)</span>
              </div>
              <p className="text-muted leading-relaxed">
                If deletion was accidental or you wish to return, simply <strong>log in to the mobile app</strong> with your original email and password before the 30-day period ends. Your account will be restored immediately.
              </p>
            </div>

            <div className="p-4 rounded-xl bg-surface-base border border-white/5 space-y-2">
              <div className="flex items-center gap-2 font-bold text-rose-400">
                <AlertOctagon className="w-4 h-4" />
                <span>Permanent Erasure (After Day 30)</span>
              </div>
              <p className="text-muted leading-relaxed">
                Once 30 days have elapsed without a login, our automated user cleanup service <strong>permanently deletes</strong> your profile, chat messages, and memory embeddings from our PostgreSQL servers.
              </p>
            </div>
          </div>
        </section>

        {/* Data Retention & Erasure Policy */}
        <section className="mt-12 space-y-6">
          <div className="space-y-1">
            <h2 className="font-display text-xl sm:text-2xl font-bold text-white flex items-center gap-2">
              <span className="w-2.5 h-2.5 rounded-full bg-accent-cyan" />
              What Data is Deleted vs. Retained
            </h2>
            <p className="text-xs sm:text-sm text-muted">
              We comply strictly with the Google Play Data Safety Policy and GDPR/CCPA privacy standards.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Deleted Data */}
            <div className="p-5 rounded-2xl bg-surface-card border border-rose-500/20 space-y-4">
              <div className="flex items-center gap-2 text-sm font-bold text-rose-400">
                <XCircle className="w-4 h-4" />
                <span>Permanently Deleted</span>
              </div>
              <ul className="space-y-2 text-xs text-muted">
                {DATA_DELETED.map((item, idx) => (
                  <li key={idx} className="flex items-start gap-2">
                    <span className="text-rose-400 font-bold">•</span>
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>

            {/* Retained Data */}
            <div className="p-5 rounded-2xl bg-surface-card border border-white/10 space-y-4">
              <div className="flex items-center gap-2 text-sm font-bold text-muted-soft">
                <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                <span>Retained Exclusively for Legal Compliance</span>
              </div>
              <ul className="space-y-2 text-xs text-muted">
                {DATA_RETAINED.map((item, idx) => (
                  <li key={idx} className="flex items-start gap-2">
                    <span className="text-emerald-400 font-bold">•</span>
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </section>

        {/* Subscription Notice */}
        <section className="mt-12 p-6 rounded-2xl bg-surface-card border border-amber-500/25 space-y-3">
          <div className="flex items-center gap-2.5 text-amber-300 font-bold text-sm sm:text-base">
            <CreditCard className="w-5 h-5 text-amber-400" />
            <span>Important Notice for VIP Subscribers</span>
          </div>
          <p className="text-xs sm:text-sm text-muted leading-relaxed">
            Deleting your Lashara account <strong>does not automatically cancel active recurring subscriptions</strong> managed through Google Play. To avoid unwanted recurring charges, please cancel your VIP subscription via the Google Play Store app:
          </p>
          <ol className="list-decimal pl-5 space-y-1 text-xs text-muted-soft">
            <li>Open the <strong>Google Play Store</strong> app on your Android device.</li>
            <li>Tap your profile icon in the top right corner.</li>
            <li>Tap <strong>Payments & subscriptions</strong> ➔ <strong>Subscriptions</strong>.</li>
            <li>Select <strong>Lashara</strong> and tap <strong>Cancel subscription</strong>.</li>
          </ol>
        </section>

        {/* Alternative Method: Email Deletion Request */}
        <section className="mt-12 p-6 rounded-2xl bg-gradient-to-b from-surface-card to-surface-base border border-white/10 space-y-4">
          <div className="space-y-1">
            <h3 className="font-display text-lg font-bold text-white flex items-center gap-2">
              <Mail className="w-5 h-5 text-primary" />
              Already Uninstalled the App? Request Deletion by Email
            </h3>
            <p className="text-xs sm:text-sm text-muted">
              If you no longer have the app installed or have lost access to your device, you can submit a manual deletion request to our privacy team.
            </p>
          </div>

          <div className="p-4 rounded-xl bg-surface-base border border-white/5 space-y-3 text-xs text-muted">
            <p>
              Please send an email from the <strong>email address associated with your Lashara account</strong> to:
            </p>
            <div className="flex flex-wrap items-center gap-3">
              <a
                href={mailtoUrl}
                className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-primary hover:bg-primary-hover text-white font-bold transition-all shadow-[0_0_20px_rgba(255,94,142,0.3)]"
              >
                <Mail className="w-4 h-4" />
                <span>Send Deletion Email</span>
              </a>

              <span className="font-mono text-xs text-muted-soft select-all px-3 py-2 rounded-lg bg-surface-card border border-white/10">
                {APP_CONFIG.supportEmail}
              </span>
            </div>
            <p className="text-[11px] text-muted-soft">
              * Verification of email ownership is required before manual database removal is executed. Requests are processed within 48 business hours.
            </p>
          </div>
        </section>

        {/* FAQ Section */}
        <section className="mt-12 space-y-6">
          <h2 className="font-display text-xl sm:text-2xl font-bold text-white flex items-center gap-2">
            <HelpCircle className="w-5 h-5 text-accent-violetLight" />
            Frequently Asked Questions
          </h2>

          <div className="space-y-3 text-xs sm:text-sm">
            <div className="p-4 rounded-xl bg-surface-card border border-white/10 space-y-1.5">
              <h4 className="font-bold text-white">Can I recover my chat messages after 30 days?</h4>
              <p className="text-muted leading-relaxed">
                No. After the 30-day grace period, all conversation logs, memory states, and user data are permanently wiped from all servers and backups. They cannot be recovered.
              </p>
            </div>

            <div className="p-4 rounded-xl bg-surface-card border border-white/10 space-y-1.5">
              <h4 className="font-bold text-white">Are my chats used to train public AI models?</h4>
              <p className="text-muted leading-relaxed">
                No. Lashara has a strict zero-training privacy policy. Your private chats are processed purely in real-time and are never sold or used to train foundational AI models.
              </p>
            </div>

            <div className="p-4 rounded-xl bg-surface-card border border-white/10 space-y-1.5">
              <h4 className="font-bold text-white">What happens if I used Google One-Tap Sign-In?</h4>
              <p className="text-muted leading-relaxed">
                Deleting your Lashara account deletes your Lashara profile and chat records. It does not affect your Google account. You can also revoke Lashara&apos;s app permissions at any time via your Google Account Security Settings.
              </p>
            </div>
          </div>
        </section>

        {/* Bottom CTA to Privacy Policy */}
        <div className="mt-12 pt-8 border-t border-white/10 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-muted-soft">
          <span>Need more details on how your data is handled?</span>
          <Link
            href="/privacy"
            className="inline-flex items-center gap-1.5 text-primary hover:underline font-semibold"
          >
            <span>Read our Full Privacy Policy</span>
            <ExternalLink className="w-3.5 h-3.5" />
          </Link>
        </div>
      </div>

      <Footer />
    </main>
  );
}
