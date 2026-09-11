import Link from "next/link";
import { Download, Heart } from "lucide-react";
import { APP_CONFIG } from "@/lib/config";

export default function Footer() {
  return (
    <footer className="bg-[#05050A] border-t border-white/10 pt-16 pb-12 text-muted-soft">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">

        {/* Top 4-Column Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-10 pb-12 border-b border-white/5">

          {/* Brand Col (Animated Text Logo) */}
          <div className="lg:col-span-2 space-y-4">
            <Link href="/" className="flex flex-col group">
              <span className="font-display text-2xl font-black tracking-widest uppercase animate-brand-shimmer hover:scale-105 transition-transform drop-shadow-[0_0_15px_rgba(255,94,142,0.35)]">
                LASHARA
              </span>
              <span className="text-[9px] uppercase tracking-widest text-muted-soft font-mono font-semibold">
                AI Companions
              </span>
            </Link>

            <p className="text-xs sm:text-sm text-muted leading-relaxed max-w-sm">
              Lashara is a character-driven AI companion platform where users discover companions and build conversations that feel personal.
            </p>

            <div className="pt-2">
              <a
                href={APP_CONFIG.playStoreUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-2.5 px-4 py-2.5 rounded-xl bg-surface-card hover:bg-surface-elevated border border-white/10 text-xs font-bold text-white transition-all shadow-xs"
              >
                <Download className="w-3.5 h-3.5 text-primary" />
                <span>Get Android App on Google Play</span>
              </a>
            </div>
          </div>

          {/* Product Links */}
          <div className="space-y-3">
            <h4 className="text-xs font-bold uppercase tracking-wider text-white">Product</h4>
            <ul className="space-y-2 text-xs">
              <li>
                <Link href="/#characters" className="hover:text-white transition-colors">
                  Characters
                </Link>
              </li>
              <li>
                <Link href="/#features" className="hover:text-white transition-colors">
                  Platform Features
                </Link>
              </li>
              <li>
                <Link href="/#preview" className="hover:text-white transition-colors">
                  Chat Preview
                </Link>
              </li>
              <li>
                <Link href="/#vip" className="hover:text-white transition-colors">
                  VIP Membership
                </Link>
              </li>
              <li>
                <Link href="/#how-it-works" className="hover:text-white transition-colors">
                  How It Works
                </Link>
              </li>
            </ul>
          </div>

          {/* Archetypes */}
          <div className="space-y-3">
            <h4 className="text-xs font-bold uppercase tracking-wider text-white">Archetypes</h4>
            <ul className="space-y-2 text-xs">
              <li>
                <Link href="/#characters" className="hover:text-white transition-colors">
                  Childhood Friend
                </Link>
              </li>
              <li>
                <Link href="/#characters" className="hover:text-white transition-colors">
                  Tsundere & Netrunners
                </Link>
              </li>
              <li>
                <Link href="/#characters" className="hover:text-white transition-colors">
                  Romance Companions
                </Link>
              </li>
              <li>
                <Link href="/#characters" className="hover:text-white transition-colors">
                  Sci-Fi Stargazers
                </Link>
              </li>
              <li>
                <Link href="/#characters" className="hover:text-white transition-colors">
                  Co-op Gamers
                </Link>
              </li>
            </ul>
          </div>

          {/* Legal & Support */}
          <div className="space-y-3">
            <h4 className="text-xs font-bold uppercase tracking-wider text-white">Legal & Support</h4>
            <ul className="space-y-2 text-xs">
              <li>
                <Link href="/#faq" className="hover:text-white transition-colors">
                  Frequently Asked Questions
                </Link>
              </li>
              <li>
                <a href={`mailto:${APP_CONFIG.supportEmail}`} className="hover:text-white transition-colors">
                  Contact Support
                </a>
              </li>
              <li>
                <Link href="/privacy" className="text-muted hover:text-white transition-colors">
                  Privacy Policy
                </Link>
              </li>
              <li>
                <Link href="/terms" className="text-muted hover:text-white transition-colors">
                  Terms of Service
                </Link>
              </li>
              <li>
                <Link href="/delete-account" className="text-muted hover:text-rose-400 transition-colors">
                  Delete Account
                </Link>
              </li>
            </ul>
          </div>

        </div>

        {/* Bottom Disclaimers & Copyright */}
        <div className="pt-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-[11px] text-muted-dark">
          <p>© {new Date().getFullYear()} Lashara AI. All rights reserved.</p>
          <div className="flex items-center gap-4">
            <Link href="/privacy" className="hover:text-white transition-colors">
              Privacy
            </Link>
            <span>•</span>
            <Link href="/terms" className="hover:text-white transition-colors">
              Terms
            </Link>
            <span>•</span>
            <Link href="/delete-account" className="hover:text-rose-400 transition-colors">
              Delete Account
            </Link>
          </div>
        </div>

      </div>
    </footer>
  );
}
