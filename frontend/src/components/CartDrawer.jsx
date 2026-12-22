import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { X, ShoppingBag, Tag, CheckCircle2, ChevronRight, Sparkles } from "lucide-react";
import { useCart } from "../context/CartContext";
import { CartItem } from "./CartItem";
import { Button } from "./Button";
import { motion, AnimatePresence } from "framer-motion";
import { evaluateCoupon } from "../utils/couponUtils";

export const CartDrawer = ({ isOpen, onClose }) => {
  const {
    cart,
    cartTotal,
    cartCount,
    discountAmount,
    finalTotal,
    availableCoupons,
    appliedCoupon,
    couponError,
    setCouponError,
    validatingCoupon,
    applyCoupon,
    removeCoupon,
    fetchAvailableCoupons
  } = useCart();

  const navigate = useNavigate();
  const [promoInput, setPromoInput] = useState("");
  const [showPromoInput, setShowPromoInput] = useState(false);
  const [expandedCouponCode, setExpandedCouponCode] = useState(null);

  // Refresh coupons & prevent background scroll when drawer opens
  useEffect(() => {
    if (isOpen) {
      document.body.style.overflow = "hidden";
      fetchAvailableCoupons();
    } else {
      document.body.style.overflow = "unset";
    }
    return () => {
      document.body.style.overflow = "unset";
    };
  }, [isOpen]);

  const handleCheckoutClick = () => {
    onClose();
    navigate("/checkout");
  };

  const handleManualApply = async (e) => {
    e.preventDefault();
    if (!promoInput.trim()) return;
    const ok = await applyCoupon(promoInput);
    if (ok) {
      setPromoInput("");
      setShowPromoInput(false);
    }
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          {/* Backdrop Overlay */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 0.4 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 bg-black z-50 transition-opacity"
          />

          {/* Slide-out Sidebar */}
          <motion.div
            initial={{ x: "100%" }}
            animate={{ x: 0 }}
            exit={{ x: "100%" }}
            transition={{ type: "tween", duration: 0.35, ease: [0.16, 1, 0.3, 1] }}
            className="fixed right-0 top-0 bottom-0 w-full sm:max-w-md bg-brand-bg shadow-2xl z-50 flex flex-col h-full"
          >
            {/* Header */}
            <div className="flex items-center justify-between px-6 py-4 border-b border-brand-card/50 bg-white">
              <div className="flex items-center gap-2">
                <ShoppingBag size={18} className="text-brand-dark" />
                <h2 className="font-serif text-lg font-semibold text-brand-dark">Your Cart</h2>
                <span className="bg-brand-card text-brand-dark text-xs px-2.5 py-0.5 rounded-full font-sans font-semibold">
                  {cartCount}
                </span>
              </div>
              <button
                onClick={onClose}
                className="p-1 rounded-full hover:bg-brand-bg text-brand-grey hover:text-brand-dark transition-colors"
              >
                <X size={20} />
              </button>
            </div>

            {/* Scrollable Body */}
            <div className="flex-grow overflow-y-auto px-5 py-4 space-y-4">
              {cart.length === 0 ? (
                <div className="flex flex-col items-center justify-center h-full text-center py-12">
                  <div className="w-16 h-16 rounded-full bg-brand-card flex items-center justify-center text-brand-grey mb-4">
                    <ShoppingBag size={24} />
                  </div>
                  <h3 className="font-serif text-base font-semibold text-brand-dark mb-1">
                    Your cart is empty
                  </h3>
                  <p className="text-xs text-brand-grey max-w-[240px] mb-6">
                    Add our sunscreen or gentle face wash to start your daily skin ritual.
                  </p>
                  <Button
                    variant="outline"
                    onClick={() => {
                      onClose();
                      navigate("/");
                    }}
                    size="sm"
                  >
                    Continue Shopping
                  </Button>
                </div>
              ) : (
                <>
                  {/* Top Savings Banner */}
                  {discountAmount > 0 && (
                    <div className="bg-brand-green/10 border border-brand-green/25 text-brand-green rounded-xl px-3.5 py-2 text-xs font-medium flex items-center gap-2">
                      <Sparkles size={14} className="shrink-0" />
                      <span>
                        You saved <strong className="font-bold">₹{discountAmount}</strong> on this order
                      </span>
                    </div>
                  )}

                  {/* Top Available Offers / Coupons Section */}
                  <div className="bg-white rounded-2xl border border-brand-card/60 p-3.5 shadow-sm space-y-2.5">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-1.5 text-xs font-semibold text-brand-dark">
                        <Tag size={14} className="text-brand-accent" />
                        <span>Available offers for you ({availableCoupons.length})</span>
                      </div>
                      <button
                        type="button"
                        onClick={() => {
                          setShowPromoInput(!showPromoInput);
                          setCouponError("");
                        }}
                        className="text-[11px] font-semibold text-brand-accent hover:underline flex items-center gap-0.5"
                      >
                        {showPromoInput ? "Hide code" : "Enter code"}
                        <ChevronRight size={12} />
                      </button>
                    </div>

                    {/* Manual Promo Code Input */}
                    {showPromoInput && (
                      <form onSubmit={handleManualApply} className="flex gap-2 pt-1">
                        <input
                          type="text"
                          value={promoInput}
                          onChange={(e) => {
                            setPromoInput(e.target.value.toUpperCase());
                            setCouponError("");
                          }}
                          placeholder="Enter coupon code"
                          className="flex-grow px-3 py-1.5 bg-brand-bg/60 border border-brand-card rounded-lg text-xs uppercase focus:outline-none focus:border-brand-dark"
                        />
                        <Button
                          type="submit"
                          disabled={validatingCoupon || !promoInput.trim()}
                          size="sm"
                          className="px-3 py-1.5 text-[11px]"
                        >
                          {validatingCoupon ? "..." : "Apply"}
                        </Button>
                      </form>
                    )}

                    {/* Multiple Offer Cards (Horizontal Scroll) */}
                    {availableCoupons.length > 0 && (
                      <div className="flex gap-2.5 overflow-x-auto pb-1 snap-x">
                        {availableCoupons.map((c) => {
                          const evalResult = evaluateCoupon(c, cart, cartTotal);
                          const isApplied = appliedCoupon?.code === c.code;
                          const isExpanded = expandedCouponCode === c.code;

                          return (
                            <div
                              key={c.code}
                              className={`snap-start shrink-0 rounded-xl border p-3 transition-all flex flex-col justify-between ${
                                availableCoupons.length === 1 ? "w-full" : "w-[240px]"
                              } ${
                                isApplied
                                  ? "border-brand-green/50 bg-brand-green/[0.04]"
                                  : "border-brand-card bg-brand-bg/30"
                              }`}
                            >
                              <div className="space-y-1">
                                <div className="text-xs font-bold text-brand-dark leading-snug">
                                  {evalResult.headline}
                                </div>
                                <div
                                  className={`text-[11px] font-medium leading-snug ${
                                    evalResult.eligible ? "text-brand-green" : "text-brand-grey"
                                  }`}
                                >
                                  {evalResult.subtext}
                                </div>
                                <button
                                  type="button"
                                  onClick={() =>
                                    setExpandedCouponCode(isExpanded ? null : c.code)
                                  }
                                  className="text-[10px] underline text-brand-dark/80 hover:text-brand-dark font-medium"
                                >
                                  {isExpanded ? "Hide details" : "View details"}
                                </button>
                                {isExpanded && (
                                  <p className="text-[10px] text-brand-grey pt-0.5 leading-relaxed">
                                    {c.description}
                                    {c.min_purchase > 0 ? ` (Min spend: ₹${c.min_purchase})` : ""}
                                  </p>
                                )}
                              </div>

                              <div className="mt-2.5 pt-2 border-t border-dashed border-brand-card flex items-center justify-between gap-2">
                                <div className="flex items-center gap-1.5 min-w-0">
                                  <span className="font-mono text-[11px] font-bold tracking-wider text-brand-dark truncate">
                                    {c.code}
                                  </span>
                                  {isApplied && (
                                    <span className="inline-flex items-center gap-0.5 text-[10px] font-semibold text-brand-green shrink-0">
                                      <CheckCircle2 size={11} />
                                      Applied
                                    </span>
                                  )}
                                </div>

                                {isApplied ? (
                                  <button
                                    type="button"
                                    onClick={removeCoupon}
                                    className="text-[11px] font-semibold text-brand-dark hover:text-[#c24b4b] transition-colors shrink-0"
                                  >
                                    Remove
                                  </button>
                                ) : (
                                  <button
                                    type="button"
                                    onClick={() => applyCoupon(c)}
                                    disabled={validatingCoupon}
                                    className={`text-[11px] font-bold uppercase tracking-wider shrink-0 transition-colors ${
                                      evalResult.eligible
                                        ? "text-brand-accent hover:text-brand-dark"
                                        : "text-brand-grey hover:text-brand-dark"
                                    }`}
                                  >
                                    Apply
                                  </button>
                                )}
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    )}

                    {couponError && (
                      <p className="text-[11px] text-[#c24b4b] font-medium leading-snug">
                        {couponError}
                      </p>
                    )}
                  </div>

                  {/* Cart Items Card */}
                  <div className="bg-white rounded-2xl border border-brand-card/60 px-4 py-1 shadow-sm divide-y divide-brand-card/50">
                    {cart.map((item) => (
                      <CartItem key={item.id} item={item} />
                    ))}
                  </div>
                </>
              )}
            </div>

            {/* Bottom summary / checkout actions */}
            {cart.length > 0 && (
              <div className="bg-white border-t border-brand-card/50 px-6 py-4 space-y-3">
                {/* Applied Offer Pill */}
                {appliedCoupon && discountAmount > 0 && (
                  <div className="flex items-center justify-between bg-brand-accent/10 border border-brand-accent/20 rounded-xl px-3 py-1.5 text-xs">
                    <div className="flex items-center gap-1.5">
                      <span className="font-mono font-bold text-brand-dark">{appliedCoupon.code}</span>
                      <span className="inline-flex items-center gap-0.5 text-brand-green font-semibold text-[11px]">
                        <CheckCircle2 size={12} /> Applied
                      </span>
                    </div>
                    <button
                      type="button"
                      onClick={removeCoupon}
                      className="text-[11px] font-semibold text-brand-dark hover:text-[#c24b4b]"
                    >
                      Remove
                    </button>
                  </div>
                )}

                <div className="space-y-1.5 text-xs">
                  <div className="flex justify-between text-brand-grey">
                    <span>Order Total</span>
                    <span className="font-medium text-brand-dark">₹{cartTotal}</span>
                  </div>
                  {discountAmount > 0 && (
                    <div className="flex justify-between text-brand-green font-medium">
                      <span>Item Discounts ({appliedCoupon?.code})</span>
                      <span>-₹{discountAmount}</span>
                    </div>
                  )}
                  <div className="flex justify-between text-brand-grey">
                    <span>Shipping</span>
                    <span className="font-semibold text-brand-green">FREE</span>
                  </div>
                  <div className="flex justify-between text-base font-semibold text-brand-dark pt-1.5 border-t border-brand-card/40">
                    <span className="font-serif">To pay</span>
                    <span>₹{finalTotal}</span>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-2 pt-1">
                  <Button
                    variant="outline"
                    onClick={() => {
                      onClose();
                      navigate("/cart");
                    }}
                    className="w-full py-3 text-xs"
                  >
                    View Full Cart
                  </Button>
                  <Button
                    onClick={handleCheckoutClick}
                    className="w-full py-3 text-xs"
                  >
                    Checkout
                  </Button>
                </div>
              </div>
            )}
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
};
export default CartDrawer;
