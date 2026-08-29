import Link from "next/link";
import Image from "next/image";
import { Download, Heart } from "lucide-react";
import { APP_CONFIG } from "@/lib/config";

export default function Footer() {
  return (
    <footer className="bg-[#05050A] border-t border-white/10 pt-16 pb-12 text-muted-soft">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        
        {/* Top 4-Column Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-10 pb-12 border-b border-white/5">
          
          {/* Brand Col */}
          <div className="lg:col-span-2 space-y-4">
            <Link href="/" className="flex items-center gap-2.5 group">
              <div className="relative w-8 h-8 rounded-xl overflow-hidden border border-white/20 shadow-md bg-[#0E0D18]">
                <Image
                  src="/images/lashara_logo.jpg"
                  alt="Lashara Logo"
                  fill
                  className="object-cover"
                />
              </div>
              <span className="font-display text-lg font-bold text-white tracking-wider">
                LASHARA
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
                className="inline-flex items-center gap-2.5 px-4 py-2 rounded-xl bg-surface-card hover:bg-surface-elevated border border-white/10 text-xs font-semibold text-white transition-all shadow-xs"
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
                <a href="#characters" className="hover:text-white transition-colors">
                  Characters
                </a>
              </li>
              <li>
                <a href="#features" className="hover:text-white transition-colors">
                  Platform Features
                </a>
              </li>
              <li>
                <a href="#preview" className="hover:text-white transition-colors">
                  Chat Preview
                </a>
              </li>
              <li>
                <a href="#vip" className="hover:text-white transition-colors">
                  VIP Membership
                </a>
              </li>
              <li>
                <a href="#how-it-works" className="hover:text-white transition-colors">
                  How It Works
                </a>
              </li>
            </ul>
          </div>

          {/* Archetypes */}
          <div className="space-y-3">
            <h4 className="text-xs font-bold uppercase tracking-wider text-white">Archetypes</h4>
            <ul className="space-y-2 text-xs">
              <li>
                <a href="#characters" className="hover:text-white transition-colors">
                  Childhood Friend
                </a>
              </li>
              <li>
                <a href="#characters" className="hover:text-white transition-colors">
                  Tsundere & Netrunners
                </a>
              </li>
              <li>
                <a href="#characters" className="hover:text-white transition-colors">
                  Royal Maids & Romance
                </a>
              </li>
              <li>
                <a href="#characters" className="hover:text-white transition-colors">
                  Sci-Fi Stargazers
                </a>
              </li>
              <li>
                <a href="#characters" className="hover:text-white transition-colors">
                  Co-op Gamers
                </a>
              </li>
            </ul>
          </div>

          {/* Legal & Support */}
          <div className="space-y-3">
            <h4 className="text-xs font-bold uppercase tracking-wider text-white">Legal & Support</h4>
            <ul className="space-y-2 text-xs">
              <li>
                <a href="#faq" className="hover:text-white transition-colors">
                  Frequently Asked Questions
                </a>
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
            </ul>
          </div>

        </div>

        {/* Bottom Disclaimers & Copyright */}
        <div className="pt-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-muted-dark">
          <p>
            © {new Date().getFullYear()} Lashara AI Companion. All rights reserved.
          </p>

          <p className="flex items-center gap-1">
            <span>Crafted with</span>
            <Heart className="w-3 h-3 text-primary fill-primary" />
            <span>for personal AI storytelling</span>
          </p>
        </div>

      </div>
    </footer>
  );
}
