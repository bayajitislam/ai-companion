import Navbar from "@/components/Navbar";
import Hero from "@/components/Hero";
import StatsBar from "@/components/StatsBar";
import CharacterShowcase from "@/components/CharacterShowcase";
import Differentiation from "@/components/Differentiation";
import ChatPreview from "@/components/ChatPreview";
import Categories from "@/components/Categories";
import HowItWorks from "@/components/HowItWorks";
import MobileAppShowcase from "@/components/MobileAppShowcase";
import VipSection from "@/components/VipSection";
import EmotionalBanner from "@/components/EmotionalBanner";
import FAQ from "@/components/FAQ";
import FinalCta from "@/components/FinalCta";
import Footer from "@/components/Footer";

export default function LandingPage() {
  return (
    <main className="min-h-screen bg-background text-white flex flex-col selection:bg-primary selection:text-white">
      {/* 01: Navigation */}
      <Navbar />

      {/* 02: Hero */}
      <Hero />

      {/* 03: Live Social Proof & Trust Stats Bar */}
      <StatsBar />

      {/* 04: Character Showcase */}
      <CharacterShowcase />

      {/* 04: Product Differentiation */}
      <Differentiation />

      {/* 05: Interactive Live Chat Preview */}
      <ChatPreview />

      {/* 06: Archetype Categories Matrix */}
      <Categories />

      {/* 07: Simple 3-Step How It Works */}
      <HowItWorks />

      {/* 08: Native Android & Web App Showcase */}
      <MobileAppShowcase />

      {/* 09: Free vs VIP Quota Membership */}
      <VipSection />

      {/* 10: Emotional Brand Statement */}
      <EmotionalBanner />

      {/* 11: Accessible Accordion FAQ */}
      <FAQ />

      {/* 12: High-Conversion Closing Call To Action */}
      <FinalCta />

      {/* 13: Footer */}
      <Footer />
    </main>
  );
}
