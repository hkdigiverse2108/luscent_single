import React, { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Sparkles, CheckCircle2, ShieldCheck, ChevronLeft, ChevronRight, ShoppingBag, Star, Droplets, Leaf } from "lucide-react";
import { Loader } from "../components/Loader";
import { Button } from "../components/Button";
import { ProductCard } from "../components/ProductCard";
import { TrustBadgeStrip } from "../components/TrustBadgeStrip";
import { TestimonialCard } from "../components/TestimonialCard";
import TestimonialsSection from "../components/TestimonialsSection";
import { FAQAccordion } from "../components/FAQAccordion";
import { ScrollReveal } from "../components/ScrollReveal";
import { BeforeAfterComparison } from "../components/BeforeAfterComparison";
import { OfferCard } from "../components/OfferCard";
import { API_URL } from "../config";



export const HomePage = () => {
  const [productList, setProductList] = useState([]);
  const [loadingProducts, setLoadingProducts] = useState(true);
  const [loadingContent, setLoadingContent] = useState(true);
  const [heroSlides, setHeroSlides] = useState([]);
  const [bannerText, setBannerText] = useState(null);
  const [testimonialsList, setTestimonialsList] = useState([]);
  const [faqList, setFaqList] = useState([]);
  const [beforeImage, setBeforeImage] = useState("/before-skin.png");
  const [afterImage, setAfterImage] = useState("/after-skin.png");
  const [offerCardData, setOfferCardData] = useState(null);

  useEffect(() => {
    const loadProducts = async () => {
      try {
        const res = await fetch(`${API_URL}/api/products`, { cache: 'no-store' });
        if (res.ok) {
          const data = await res.json();
          if (data && data.length > 0) {
            setProductList(data);
          }
        }
      } catch (err) {
        console.warn("FastAPI backend not available:", err.message);
      } finally {
        setLoadingProducts(false);
      }
    };
    const loadContent = async () => {
      try {
        const res = await fetch(`${API_URL}/api/content`, { cache: 'no-store' });
        if (res.ok) {
          const data = await res.json();
          if (data.hero_slides) setHeroSlides(data.hero_slides);
          if (data.homepage_banner) setBannerText(data.homepage_banner);
          if (data.testimonials) setTestimonialsList(data.testimonials);
          if (data.faq_categories) setFaqList(data.faq_categories);
          if (data.before_after) {
            if (data.before_after.beforeImage) setBeforeImage(data.before_after.beforeImage);
            if (data.before_after.afterImage) setAfterImage(data.before_after.afterImage);
          }
          if (data.offer_card) {
            setOfferCardData(data.offer_card);
          }
        }
      } catch (err) {
        console.warn("Content API not available, using static defaults:", err.message);
      } finally {
        setLoadingContent(false);
      }
    };
    loadProducts();
    loadContent();
  }, []);

  // Extract products
  const sunscreen = productList.find(p => p.id === "sunscreen");
  const faceWash = productList.find(p => p.id === "face-wash");
  const combo = productList.find(p => p.id === "combo");

  const [activeSlide, setActiveSlide] = useState(0);
  const [slideRatios, setSlideRatios] = useState({});

  const handleImageLoad = (idx, e) => {
    const { naturalWidth, naturalHeight } = e.target;
    if (naturalWidth && naturalHeight) {
      setSlideRatios((prev) => ({
        ...prev,
        [idx]: naturalWidth / naturalHeight,
      }));
    }
  };

  // Get first 3 FAQs for preview
  const faqPreview = faqList && faqList.length > 0 && faqList[0].questions
    ? faqList[0].questions.slice(0, 3)
    : [];

  const activesList = [
    {
      name: "Niacinamide",
      desc: "Deeply repairs the skin barrier, reduces redness, regulates oil secretion, and fades hyperpigmentation.",
      bg: "bg-brand-accent/5",
      text: "text-brand-accent"
    },
    {
      name: "Salicylic Acid",
      desc: "Gentle oil-soluble BHA that exfoliates skin pores, eliminates dead cells, and prevents active breakouts.",
      bg: "bg-brand-secondary/5",
      text: "text-brand-secondary"
    },
    {
      name: "Vitamin E",
      desc: "A potent lipophilic antioxidant that neutralizes free radicals, boosts skin elasticity, and retains moisture.",
      bg: "bg-brand-green/5",
      text: "text-brand-green"
    },
    {
      name: "Licorice Extract",
      desc: "Dermat-loved botanical lightener that inhibits melanin production, soothing irritations and brightening tone.",
      bg: "bg-brand-dark/5",
      text: "text-brand-dark"
    }
  ];

  if (loadingProducts || loadingContent) {
    return <Loader />;
  }

  if (!heroSlides || heroSlides.length === 0) {
    return null; // Avoid crash if no slides
  }

  const activeRatio = slideRatios[activeSlide] || (activeSlide === 0 ? 2.4 : 1.79);

  return (
    <div className="pt-20 pb-12 overflow-x-hidden">
      {/* 1. Full-Screen Widescreen Hero Banner (Slideshow) */}
      <section className="w-full">
        <div 
          className="relative w-full overflow-hidden md:aspect-[21/9] bg-brand-bg transition-[aspect-ratio] duration-300"
          style={{ aspectRatio: activeRatio }}
        >
          {/* Active Banner Slide */}
          <Link
            to={heroSlides[activeSlide].link}
            className="block w-full h-full animate-fade-in relative group"
            key={activeSlide}
          >
            <img
              src={heroSlides[activeSlide].image}
              alt={heroSlides[activeSlide].title}
              onLoad={(e) => handleImageLoad(activeSlide, e)}
              className="w-full h-full object-cover transition-transform duration-700 group-hover:scale-105"
              onError={(e) => {
                // Fallback placeholder showing title if graphic file is not yet generated
                e.target.src = `https://placehold.co/1200x500/FAF8F5/1C1B19?text=${encodeURIComponent(
                  heroSlides[activeSlide].title
                )}`;
              }}
            />
            {/* Elegant Text Overlay */}
            <div className="absolute inset-0 flex flex-col items-start justify-end text-left px-5 sm:px-8 md:px-16 lg:px-24 pb-3 sm:pb-8 md:pb-16 lg:pb-20 z-10">
              <div className="max-w-[85%] sm:max-w-xl md:max-w-2xl">
                {heroSlides[activeSlide].tag && (
                  <span className="inline-block text-white/90 text-[9px] sm:text-xs md:text-sm font-bold tracking-[0.15em] sm:tracking-[0.2em] uppercase mb-1 sm:mb-2 md:mb-3 bg-black/40 px-2.5 py-0.5 sm:px-4 sm:py-1.5 rounded-full backdrop-blur-md border border-white/10 shadow-sm">
                    {heroSlides[activeSlide].tag}
                  </span>
                )}
                {heroSlides[activeSlide].title && (
                  <h2 className="text-white text-base sm:text-3xl md:text-5xl lg:text-6xl font-serif leading-tight mb-1 sm:mb-2 md:mb-3 drop-shadow-lg">
                    {heroSlides[activeSlide].title}
                  </h2>
                )}
                {heroSlides[activeSlide].desc && (
                  <p className="text-white/90 text-[10px] sm:text-sm md:text-lg lg:text-xl font-light drop-shadow-md mb-1.5 sm:mb-3 md:mb-5 line-clamp-2 sm:line-clamp-none">
                    {heroSlides[activeSlide].desc}
                  </p>
                )}
                {/* CTA Button (Positioned in Lower-Left) */}
                <div>
                  <button
                    type="button"
                    onClick={(e) => {
                      e.preventDefault();
                      e.stopPropagation();
                      const targetEl = document.getElementById("our-essentials");
                      if (targetEl) {
                        targetEl.scrollIntoView({ behavior: "smooth" });
                      } else if (heroSlides[activeSlide]?.link) {
                        window.location.href = heroSlides[activeSlide].link;
                      }
                    }}
                    className="inline-flex items-center gap-1 sm:gap-2.5 px-2.5 py-1 sm:px-7 sm:py-3 md:px-9 md:py-3.5 bg-brand-accent text-white font-bold text-[9px] sm:text-xs md:text-sm uppercase tracking-wider sm:tracking-widest rounded-full shadow-md md:shadow-2xl hover:bg-brand-dark transition-all duration-300 transform group-hover:scale-105 cursor-pointer"
                  >
                    <span>{heroSlides[activeSlide].ctaText || "Shop Now"}</span>
                    <ArrowRight className="w-2.5 h-2.5 sm:w-4 sm:h-4 transition-transform duration-300 group-hover:translate-x-1" />
                  </button>
                </div>
              </div>
            </div>
          </Link>

          {/* Dots Indicator Centered at the Bottom */}
          <div className="absolute bottom-2 sm:bottom-4 md:bottom-6 left-1/2 -translate-x-1/2 flex gap-1.5 sm:gap-2 z-20">
            {heroSlides.map((_, idx) => (
              <button
                key={idx}
                onClick={() => setActiveSlide(idx)}
                className={`h-1.5 sm:h-2.5 rounded-full transition-all duration-300 ${
                  activeSlide === idx ? "bg-brand-dark w-4 sm:w-6" : "bg-brand-dark/30 hover:bg-brand-dark/60 w-1.5 sm:w-2.5"
                }`}
                title={`Go to slide ${idx + 1}`}
              />
            ))}
          </div>
        </div>
      </section>

      {/* 2. Trust Strip */}
      <ScrollReveal className="max-w-7xl mx-auto px-6 mt-8">
        <TrustBadgeStrip />
      </ScrollReveal>

      {/* 2.5 Special Offers */}
      {offerCardData?.isActive && (
        <section className="max-w-7xl mx-auto px-6 mt-16">
          <ScrollReveal>
            <OfferCard 
              title={offerCardData.title}
              description={offerCardData.description}
              code={offerCardData.code}
              link={offerCardData.link}
              linkText={offerCardData.linkText}
            />
          </ScrollReveal>
        </section>
      )}

      {/* 3. Shop by Product */}
      <section id="our-essentials" className="max-w-7xl mx-auto px-6 mt-24 scroll-mt-24">
        <div className="text-center max-w-2xl mx-auto mb-16">
          <span className="text-[10px] tracking-widest uppercase font-semibold text-brand-grey mb-2 block">
            OUR ESSENTIALS
          </span>
          <h2 className="font-serif text-3xl md:text-4xl font-medium text-brand-dark mb-4">
            {bannerText.title}
          </h2>
          <p className="text-xs md:text-sm text-brand-grey">
            {bannerText.subtitle}
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {productList.map((product) => (
            <ScrollReveal key={product.id}>
              <ProductCard product={product} />
            </ScrollReveal>
          ))}
        </div>
      </section>

      {/* 4. Why Luscent Glow */}
      <section className="bg-brand-card/40 py-20 px-6 border-y border-brand-card/50 mt-24">
        <div className="max-w-7xl mx-auto">
          <div className="text-center max-w-2xl mx-auto mb-16">
            <span className="text-[10px] tracking-widest uppercase font-semibold text-brand-grey mb-2 block">
              THE LUSCENT STANDARD
            </span>
            <h2 className="font-serif text-3xl md:text-4xl font-medium text-brand-dark">
              Formulated for Daily Skin Defense
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-10">
            <div className="bg-white p-8 rounded-3xl shadow-sm border border-brand-card/40 text-left">
              <span className="w-10 h-10 rounded-full bg-brand-accent/10 text-brand-accent flex items-center justify-center mb-6 font-semibold">1</span>
              <h3 className="font-serif text-lg font-semibold text-brand-dark mb-3">Weightless, Non-Greasy Formula</h3>
              <p className="text-xs text-brand-grey leading-relaxed">
                Zero white cast. Zero stickiness. Engineered specifically for warm humid climates, absorbing instantly into a natural, velvety matte finish.
              </p>
            </div>

            <div className="bg-white p-8 rounded-3xl shadow-sm border border-brand-card/40 text-left">
              <span className="w-10 h-10 rounded-full bg-brand-secondary/10 text-brand-secondary flex items-center justify-center mb-6 font-semibold">2</span>
              <h3 className="font-serif text-lg font-semibold text-brand-dark mb-3">Clinically-Backed Actives</h3>
              <p className="text-xs text-brand-grey leading-relaxed">
                We combine physical barriers like Zinc Oxide with dermat favorites like Niacinamide, Salicylic Acid, and Licorice to active treat skin as it protects.
              </p>
            </div>

            <div className="bg-white p-8 rounded-3xl shadow-sm border border-brand-card/40 text-left">
              <span className="w-10 h-10 rounded-full bg-brand-green/10 text-brand-green flex items-center justify-center mb-6 font-semibold">3</span>
              <h3 className="font-serif text-lg font-semibold text-brand-dark mb-3">Proudly Made in Surat, Gujarat</h3>
              <p className="text-xs text-brand-grey leading-relaxed">
                Manufactured locally at Basilica Biotech in Surat under strict ISO-certified clinical standards. 100% clean, non-toxic, and transparent sourcing.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* 5. Featured Combo Banner (The Glow Duo) */}
      <section className="max-w-7xl mx-auto px-6 mt-24">
        <div className="bg-brand-dark text-white rounded-[32px] overflow-hidden grid grid-cols-1 lg:grid-cols-12 items-center relative shadow-xl">
          {/* Subtle accent circles */}
          <div className="absolute top-0 right-0 w-80 h-80 bg-brand-accent/20 rounded-full filter blur-[80px]" />

          <div className="p-8 md:p-16 lg:col-span-7 space-y-6 text-left">
            <span className="inline-block px-3 py-1 bg-brand-accent rounded-full text-[10px] uppercase font-bold tracking-widest text-white shadow-sm">
              Featured Duo Combo — Save ₹{combo.savings}
            </span>
            <h2 className="font-serif text-3xl md:text-5xl font-medium text-white leading-tight">
              The Glow Duo: Your Daily Cleansing & Protection Ritual
            </h2>
            <p className="text-xs md:text-sm text-brand-card/75 leading-relaxed max-w-xl">
              Cleanse skin gently, lift pollutants, and seal in robust Broad Spectrum protection. Features our full-sized Bright Skin Face Wash (100ml) + Ultra Light Sunscreen SPF 50+ (50ml) for a premium skincare routine.
            </p>

            <div className="flex flex-wrap gap-4 items-center pt-2">
              <div className="flex items-baseline gap-2">
                <span className="text-2xl font-bold text-white">₹{combo.price}</span>
                {Number(combo.originalPrice) > Number(combo.price) && (
                  <span className="text-xs text-white/50 line-through">₹{combo.originalPrice}</span>
                )}
              </div>
              <Link to="/product/combo">
                <Button variant="primary" className="bg-brand-accent hover:bg-[#c25a20] text-xs py-3.5 px-8 uppercase tracking-widest">
                  Get The Ritual <ArrowRight size={14} className="ml-1" />
                </Button>
              </Link>
            </div>
          </div>

          <div className="lg:col-span-5 p-8 flex justify-center bg-brand-card/5 self-stretch items-center border-t lg:border-t-0 lg:border-l border-white/10">
            <div className="relative aspect-square w-72 max-h-72 bg-white/5 rounded-2xl flex items-center justify-center p-6">
              <img
                src={combo.images[0]}
                alt="The Glow Duo Combo Pack"
                className="max-h-full max-w-full object-contain"
              />
            </div>
          </div>
        </div>
      </section>

      {/* 6. Ingredient Spotlight */}
      <section className="max-w-7xl mx-auto px-6 mt-24">
        <div className="text-center max-w-2xl mx-auto mb-16">
          <span className="text-[10px] tracking-widest uppercase font-semibold text-brand-grey mb-2 block">
            INGREDIENT SCIENCE
          </span>
          <h2 className="font-serif text-3xl md:text-4xl font-medium text-brand-dark mb-4">
            Clinical Actives Meet Clean Botanicals
          </h2>
          <p className="text-xs md:text-sm text-brand-grey">
            No filler ingredients, no skin-damaging silicones. Every single compound has a specific clinical job to do.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
          {activesList.map((act, idx) => (
            <div key={idx} className="bg-white p-6 rounded-3xl border border-brand-card/50 text-left hover:shadow-md transition-shadow duration-300">
              <span className={`inline-block px-3 py-1 rounded-full text-[10px] font-bold tracking-wider mb-4 ${act.bg} ${act.text}`}>
                {act.name}
              </span>
              <p className="text-xs text-brand-grey leading-relaxed">
                {act.desc}
              </p>
            </div>
          ))}
        </div>
      </section>

      {/* 7. Our Story Teaser */}
      <section className="bg-[#F3EFE9]/40 py-20 px-6 border-y border-brand-card/30 mt-24">
        <div className="max-w-4xl mx-auto text-center space-y-6">
          <span className="text-[10px] tracking-widest uppercase font-semibold text-brand-grey block">
            ABOUT LUSCENT GLOW
          </span>
          <h2 className="font-serif text-3xl md:text-4xl font-medium text-brand-dark leading-snug">
            "Powerful Protection. Effective Gentle Care."
          </h2>
          <p className="text-sm md:text-base text-brand-grey max-w-2xl mx-auto leading-relaxed">
            Luscent Glow was born in Surat, Gujarat out of a simple need: a premium, dermatologist-friendly sunscreen that guards skin flawlessly without leaving a sticky residue or chalky white cast.
          </p>
          <div className="pt-4">
            <Link to="/our-story">
              <Button variant="outline" className="text-xs py-3 px-6 uppercase tracking-wider">
                Read Our Full Story
              </Button>
            </Link>
          </div>
        </div>
      </section>

      {/* 8. Before & After */}
      <section className="max-w-7xl mx-auto px-6 mt-24">
        <div className="text-center max-w-2xl mx-auto mb-16">
          <span className="text-[10px] tracking-widest uppercase font-semibold text-brand-grey mb-2 block">
            PROVEN RESULTS
          </span>
          <h2 className="font-serif text-3xl md:text-4xl font-medium text-brand-dark mb-4">
            Visible Transformation
          </h2>
          <p className="text-xs md:text-sm text-brand-grey">
            See the difference our clinical actives make with consistent daily use.
          </p>
        </div>
        <ScrollReveal>
          <BeforeAfterComparison 
            beforeImage={beforeImage} 
            afterImage={afterImage} 
          />
        </ScrollReveal>
      </section>

      {/* 9. Video / Admin Testimonials */}
      <TestimonialsSection />

      {/* Customer Reviews */}
      {testimonialsList && testimonialsList.length > 0 && (
        <section className="max-w-7xl mx-auto px-6 mt-24">
          <div className="text-center max-w-2xl mx-auto mb-16">
            <span className="text-[10px] tracking-widest uppercase font-semibold text-brand-grey mb-2 block">
              LOVED BY USERS
            </span>
            <h2 className="font-serif text-3xl md:text-4xl font-medium text-brand-dark">
              Real Reviews, Radiant Skin
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {testimonialsList.slice(0, 3).map((item, index) => (
              <ScrollReveal key={item.id || index}>
                <TestimonialCard testimonial={item} />
              </ScrollReveal>
            ))}
          </div>
        </section>
      )}

      {/* 9. FAQ Preview */}
      <section className="max-w-3xl mx-auto px-6 mt-24">
        <div className="text-center mb-12">
          <span className="text-[10px] tracking-widest uppercase font-semibold text-brand-grey mb-2 block">
            HAVE QUESTIONS?
          </span>
          <h2 className="font-serif text-2xl md:text-3xl font-medium text-brand-dark mb-4">
            Common Inquiries
          </h2>
        </div>

        <FAQAccordion items={faqPreview} />

        <div className="text-center mt-8">
          <Link to="/faq" className="text-xs uppercase tracking-wider font-semibold text-brand-accent hover:underline flex items-center justify-center gap-1.5">
            View All FAQs <ArrowRight size={14} />
          </Link>
        </div>
      </section>
    </div>
  );
};
export default HomePage;
