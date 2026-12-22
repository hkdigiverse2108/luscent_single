import React, { useState, useEffect } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useCart } from "../context/CartContext";
import { useAuth } from "../context/AuthContext";
import { API_URL } from "../config";
import { Button } from "../components/Button";
import { CheckoutStepper } from "../components/CheckoutStepper";
import { CreditCard, Truck, ChevronRight, MapPin, ClipboardList, ShieldAlert, ShieldCheck } from "lucide-react";
import { getCouponBadgeText } from "../utils/couponUtils";

export const CheckoutPage = () => {
  const {
    cart,
    cartTotal,
    clearCart,
    discountAmount,
    finalTotal: grandTotal,
    availableCoupons,
    appliedCoupon,
    couponError,
    setCouponError,
    validatingCoupon,
    applyCoupon,
    removeCoupon,
    fetchAvailableCoupons
  } = useCart();

  useEffect(() => {
    fetchAvailableCoupons();
  }, []);
  const { isLoggedIn, user, login } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  // Multi-step: 1 (Shipping), 2 (Payment), 3 (Review), 4 (Confirmation)
  const [step, setStep] = useState(1);

  useEffect(() => {
    const orderIdParam = searchParams.get("order_id");
    const stepParam = searchParams.get("step");
    if (stepParam === "4" && orderIdParam) {
      clearCart();
      navigate(`/thank-you?order_id=${orderIdParam}`, { replace: true });
    }
  }, [searchParams, navigate, clearCart]);
  const [checkoutAsGuest, setCheckoutAsGuest] = useState(false);

  // Form details
  const [name, setName] = useState(user?.name || "");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState(user?.email || "");
  const [address, setAddress] = useState("");
  const [city, setCity] = useState("");
  const [shippingState, setShippingState] = useState("");
  const [pincode, setPincode] = useState("");

  const [paymentMethod, setPaymentMethod] = useState("prepaid"); // prepaid, cod
  const [onlinePaymentEnabled, setOnlinePaymentEnabled] = useState(true);
  const [activeGateway, setActiveGateway] = useState("cashfree");

  // Order result
  // Order result
  const [orderId, setOrderId] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Promo Coupons States
  const [couponCode, setCouponCode] = useState(appliedCoupon?.code || "");
  const [showAvailable, setShowAvailable] = useState(false);

  // Saved Addresses State
  const [savedAddresses, setSavedAddresses] = useState([]);
  const [selectedAddressId, setSelectedAddressId] = useState("");

  useEffect(() => {
    if (user?.email) {
      setEmail(prev => prev || user.email);
      try {
        const saved = JSON.parse(localStorage.getItem(`luscent_addresses_${user.email}`) || "[]");
        setSavedAddresses(saved);
        const defaultAddr = saved.find(a => a.isDefault) || saved[0];
        if (defaultAddr) {
          setSelectedAddressId(defaultAddr.id);
          setName(defaultAddr.receiverName || user.name || "");
          setPhone(defaultAddr.phone || "");
          setAddress(defaultAddr.street || "");
          setCity(defaultAddr.city || "");
          setShippingState(defaultAddr.state || "");
          setPincode(defaultAddr.pincode || "");
        }
      } catch (e) {
        console.error("Error loading saved addresses in checkout:", e);
      }
    }
  }, [user]);

  const handleSelectSavedAddress = (addr) => {
    setSelectedAddressId(addr.id);
    setName(addr.receiverName || user?.name || "");
    setPhone(addr.phone || "");
    setAddress(addr.street || "");
    setCity(addr.city || "");
    setShippingState(addr.state || "");
    setPincode(addr.pincode || "");
  };

  // Coupon list is fetched and managed in CartContext

  useEffect(() => {
    const fetchSettings = async () => {
      try {
        const res = await fetch(`${API_URL}/api/settings/public`);
        if (res.ok) {
          const data = await res.json();
          const enabled = data.online_payment_enabled !== false;
          setOnlinePaymentEnabled(enabled);
          setActiveGateway(data.active_gateway || "cashfree");
          if (!enabled) {
            setPaymentMethod("cod");
          }
        }
      } catch (err) {
        console.warn("Failed to load settings:", err);
      }
    };
    fetchSettings();
  }, []);

  const handleSelectAndApplyCoupon = async (c) => {
    setCouponCode(c.code);
    const ok = await applyCoupon(c);
    if (ok) {
      setShowAvailable(false);
    }
  };

  const handleApplyCoupon = async (e) => {
    e.preventDefault();
    if (!couponCode) return;
    await applyCoupon(couponCode);
  };

  const handleShippingSubmit = (e) => {
    e.preventDefault();
    if (!name || !phone || !email || !address || !city || !shippingState || !pincode) {
      alert("Please fill in all shipping fields.");
      return;
    }
    setStep(2);
  };

  const loadCashfreeSDK = () => {
    return new Promise((resolve) => {
      if (window.Cashfree) {
        resolve(true);
        return;
      }
      const script = document.createElement("script");
      script.src = "https://sdk.cashfree.com/js/v3/cashfree.js";
      script.async = true;
      script.onload = () => resolve(true);
      script.onerror = () => resolve(false);
      document.body.appendChild(script);
    });
  };

  const loadRazorpaySDK = () => {
    return new Promise((resolve) => {
      if (window.Razorpay) {
        resolve(true);
        return;
      }
      const script = document.createElement("script");
      script.src = "https://checkout.razorpay.com/v1/checkout.js";
      script.async = true;
      script.onload = () => resolve(true);
      script.onerror = () => resolve(false);
      document.body.appendChild(script);
    });
  };

  const submitOrderToBackend = async (orderData) => {
    const token = localStorage.getItem("luscent_token");
    let finalOrderNum = "";
    let finalOrderObj = null;

    try {
      const headers = { "Content-Type": "application/json" };
      if (token) {
        headers["Authorization"] = `Bearer ${token}`;
      }
      const res = await fetch(`${API_URL}/api/orders`, {
        method: "POST",
        headers,
        body: JSON.stringify(orderData)
      });
      if (!res.ok) throw new Error("Order failed");
      const data = await res.json();
      finalOrderNum = data.order_number;
      finalOrderObj = data;
      setOrderId(finalOrderNum);
    } catch (err) {
      console.warn("FastAPI backend not available or returned error, creating mock order:", err.message);
      finalOrderNum = "LG-" + Math.floor(100000 + Math.random() * 900000);
      finalOrderObj = {
        ...orderData,
        order_number: finalOrderNum,
        status: "pending",
        created_at: new Date().toISOString()
      };
      setOrderId(finalOrderNum);
    }

    // Always persist to localStorage so test orders display in Admin dashboard even offline/in mock mode
    try {
      const savedOrders = JSON.parse(localStorage.getItem("luscent_orders") || "[]");
      savedOrders.unshift(finalOrderObj);
      localStorage.setItem("luscent_orders", JSON.stringify(savedOrders));
    } catch (e) {
      console.error("Failed to save order to localStorage:", e);
    }

    return finalOrderNum;
  };

  const handlePlaceOrder = async () => {
    if (isSubmitting) return;
    setIsSubmitting(true);

    try {
      const orderData = {
        name,
        phone,
        email: email.trim(),
        address,
        city,
        state: shippingState,
        pincode,
        paymentMethod,
        totalPrice: grandTotal,
        couponApplied: appliedCoupon ? appliedCoupon.code : null,
        discountAmount: discountAmount,
        items: cart.map(item => ({
          id: item.id,
          name: item.name,
          price: item.price,
          quantity: item.quantity,
          image: item.images?.[0] || ""
        }))
      };

      if (paymentMethod === "prepaid") {
        const tempOrderNum = "LG-" + Math.floor(100000 + Math.random() * 900000);

        if (activeGateway === "razorpay") {
          const sdkLoaded = await loadRazorpaySDK();
          if (!sdkLoaded) {
            alert("Failed to load Razorpay payment gateway SDK. Please try again.");
            setIsSubmitting(false);
            return;
          }

          try {
            const sessionRes = await fetch(`${API_URL}/api/orders/razorpay-session`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({
                amount: grandTotal,
                order_id: tempOrderNum
              })
            });

            if (!sessionRes.ok) throw new Error("Could not initialize Razorpay order");
            const sessionData = await sessionRes.json();

            if (sessionData.is_mock) {
              alert("Launching Razorpay Sandbox Checkout (Simulated Mode)... Click OK to simulate successful payment!");
              const finalOrderData = {
                ...orderData,
                order_number: tempOrderNum,
                paymentStatus: "paid",
                paymentId: "MOCK_RZP_PAYMENT"
              };
              const orderNum = await submitOrderToBackend(finalOrderData);
              clearCart();
              navigate(`/thank-you?order_id=${orderNum}`);
              return;
            }

            const options = {
              key: sessionData.key_id,
              amount: Math.round(grandTotal * 100),
              currency: sessionData.currency || "INR",
              name: "LuscentGlow",
              description: `Order Payment for ${tempOrderNum}`,
              order_id: sessionData.id,
              handler: async function (response) {
                try {
                  const finalOrderData = {
                    ...orderData,
                    order_number: tempOrderNum,
                    paymentStatus: "paid",
                    paymentId: response.razorpay_payment_id
                  };
                  const orderNum = await submitOrderToBackend(finalOrderData);
                  alert("Payment successful! Razorpay Payment ID: " + response.razorpay_payment_id);
                  clearCart();
                  navigate(`/thank-you?order_id=${orderNum}`);
                } catch (err) {
                  alert("Error saving order after payment: " + err.message);
                  setIsSubmitting(false);
                }
              },
              modal: {
                ondismiss: function () {
                  console.log("Razorpay checkout modal closed by user.");
                  setIsSubmitting(false);
                }
              },
              prefill: {
                name: name,
                email: email || user?.email || "guest@luscentglow.com",
                contact: phone
              },
              theme: {
                color: "#0F0F0F"
              }
            };

            const rzp = new window.Razorpay(options);
            rzp.on("payment.failed", function (response) {
              alert("Payment failed: " + (response.error?.description || "Payment was not completed."));
              setIsSubmitting(false);
            });
            rzp.open();
          } catch (err) {
            alert("Razorpay initialization error: " + err.message);
            setIsSubmitting(false);
          }
        } else {
          // Cashfree Gateway
          const sdkLoaded = await loadCashfreeSDK();
          if (!sdkLoaded) {
            alert("Failed to load payment gateway SDK. Please try again.");
            setIsSubmitting(false);
            return;
          }

          try {
            const sessionRes = await fetch(`${API_URL}/api/orders/cashfree-session`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({
                amount: grandTotal,
                name: name,
                phone: phone,
                email: email || user?.email || "guest@luscentglow.com",
                order_id: tempOrderNum,
                return_url: `${window.location.origin}/thank-you?order_id=${tempOrderNum}`
              })
            });

            if (!sessionRes.ok) throw new Error("Could not initialize payment session");
            const sessionData = await sessionRes.json();

            if (sessionData.is_mock) {
              alert("Launching Cashfree Sandbox Gateway Checkout (Simulated Mode)... Click OK to simulate successful payment!");
              const finalOrderData = {
                ...orderData,
                order_number: tempOrderNum,
                paymentStatus: "paid",
                paymentId: "MOCK_CF_PAYMENT"
              };
              const orderNum = await submitOrderToBackend(finalOrderData);
              clearCart();
              navigate(`/thank-you?order_id=${orderNum}`);
              return;
            }

            const finalOrderData = {
              ...orderData,
              order_number: tempOrderNum,
              paymentStatus: "paid",
              paymentId: sessionData.cf_order_id || "CF_PAYMENT"
            };
            await submitOrderToBackend(finalOrderData);

            const cashfree = window.Cashfree({
              mode: sessionData.mode
            });

            cashfree.checkout({
              paymentSessionId: sessionData.payment_session_id,
              redirectTarget: "_self"
            });
          } catch (err) {
            alert("Payment initialization error: " + err.message);
            setIsSubmitting(false);
          }
        }
      } else {
        // Cash on Delivery
        const finalOrderData = {
          ...orderData,
          paymentStatus: "unpaid"
        };
        const orderNum = await submitOrderToBackend(finalOrderData);
        clearCart();
        navigate(`/thank-you?order_id=${orderNum}`);
      }
    } catch (err) {
      console.error("Order placement error:", err);
      alert("Failed to place order. Please try again.");
      setIsSubmitting(false);
    }
  };

  // If cart is empty, redirect
  if (cart.length === 0) {
    return (
      <div className="pt-32 pb-16 text-center">
        <h2 className="font-serif text-xl font-bold text-brand-dark mb-4">No items to checkout</h2>
        <Link to="/">
          <Button variant="primary">Return Home</Button>
        </Link>
      </div>
    );
  }

  return (
    <div className="pt-24 pb-16 px-6 max-w-7xl mx-auto space-y-8">
      {/* Checkout Stepper */}
      <CheckoutStepper currentStep={step} />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start pt-6">
        {/* Main Step Forms */}
        <div className="lg:col-span-8 bg-white rounded-3xl border border-brand-card/50 shadow-sm p-6 md:p-8 text-left">
          {/* STEP 1: Shipping Info */}
          {step === 1 && (
            <form onSubmit={handleShippingSubmit} className="space-y-6">
              <h2 className="font-serif text-lg md:text-xl font-semibold text-brand-dark flex items-center gap-2 mb-2">
                <MapPin size={18} className="text-brand-accent" /> Shipping Address
              </h2>

              {savedAddresses.length > 0 && (
                <div className="space-y-3 pb-2 border-b border-brand-card/40">
                  <span className="text-xs uppercase font-bold tracking-wider text-brand-grey block">
                    Choose from Saved Addresses
                  </span>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    {savedAddresses.map((addr) => {
                      const isSelected = selectedAddressId === addr.id;
                      return (
                        <div
                          key={addr.id}
                          onClick={() => handleSelectSavedAddress(addr)}
                          className={`p-3.5 rounded-2xl border cursor-pointer transition-all ${
                            isSelected
                              ? "bg-brand-bg/70 border-brand-dark shadow-sm ring-1 ring-brand-dark"
                              : "bg-white border-brand-card/50 hover:border-brand-card"
                          }`}
                        >
                          <div className="flex items-center justify-between mb-1">
                            <span className="text-[11px] font-bold uppercase tracking-wider text-brand-dark">
                              {addr.tag || "Address"}
                            </span>
                            {addr.isDefault && (
                              <span className="text-[8px] font-bold uppercase tracking-widest bg-brand-green/10 text-brand-green px-2 py-0.5 rounded-full">
                                Default
                              </span>
                            )}
                          </div>
                          <p className="text-xs font-semibold text-brand-dark truncate">{addr.receiverName}</p>
                          <p className="text-[11px] text-brand-grey truncate">
                            {addr.street}, {addr.city}
                          </p>
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="text-xs uppercase tracking-wider font-semibold text-brand-dark block mb-1">Full Name</label>
                  <input
                    type="text"
                    required
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Jane Doe"
                    className="w-full px-4 py-3 bg-brand-bg/50 border border-brand-card rounded-xl text-xs focus:outline-none focus:border-brand-dark focus:bg-white transition-colors"
                  />
                </div>
                <div>
                  <label className="text-xs uppercase tracking-wider font-semibold text-brand-dark block mb-1">Phone Number</label>
                  <input
                    type="tel"
                    required
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    placeholder="+91 98765 43210"
                    className="w-full px-4 py-3 bg-brand-bg/50 border border-brand-card rounded-xl text-xs focus:outline-none focus:border-brand-dark focus:bg-white transition-colors"
                  />
                </div>
              </div>

              <div>
                <label className="text-xs uppercase tracking-wider font-semibold text-brand-dark block mb-1">Email Address</label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="jane@example.com"
                  className="w-full px-4 py-3 bg-brand-bg/50 border border-brand-card rounded-xl text-xs focus:outline-none focus:border-brand-dark focus:bg-white transition-colors"
                />
                <p className="text-[10px] text-brand-grey mt-1">We'll send your order confirmation and tracking link here.</p>
              </div>

              <div>
                <label className="text-xs uppercase tracking-wider font-semibold text-brand-dark block mb-1">Street Address</label>
                <input
                  type="text"
                  required
                  value={address}
                  onChange={(e) => setAddress(e.target.value)}
                  placeholder="Flat, House no., Apartment, Street"
                  className="w-full px-4 py-3 bg-brand-bg/50 border border-brand-card rounded-xl text-xs focus:outline-none focus:border-brand-dark focus:bg-white transition-colors"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <div>
                  <label className="text-xs uppercase tracking-wider font-semibold text-brand-dark block mb-1">City</label>
                  <input
                    type="text"
                    required
                    value={city}
                    onChange={(e) => setCity(e.target.value)}
                    placeholder="Surat"
                    className="w-full px-4 py-3 bg-brand-bg/50 border border-brand-card rounded-xl text-xs focus:outline-none focus:border-brand-dark focus:bg-white transition-colors"
                  />
                </div>
                <div>
                  <label className="text-xs uppercase tracking-wider font-semibold text-brand-dark block mb-1">State</label>
                  <input
                    type="text"
                    required
                    value={shippingState}
                    onChange={(e) => setShippingState(e.target.value)}
                    placeholder="Gujarat"
                    className="w-full px-4 py-3 bg-brand-bg/50 border border-brand-card rounded-xl text-xs focus:outline-none focus:border-brand-dark focus:bg-white transition-colors"
                  />
                </div>
                <div>
                  <label className="text-xs uppercase tracking-wider font-semibold text-brand-dark block mb-1">Pincode</label>
                  <input
                    type="text"
                    required
                    value={pincode}
                    onChange={(e) => setPincode(e.target.value)}
                    placeholder="395007"
                    className="w-full px-4 py-3 bg-brand-bg/50 border border-brand-card rounded-xl text-xs focus:outline-none focus:border-brand-dark focus:bg-white transition-colors"
                  />
                </div>
              </div>

              <div className="pt-4 border-t border-brand-card/50 flex justify-end">
                <Button type="submit" className="text-xs uppercase tracking-wider px-8 py-3.5 flex items-center gap-1.5">
                  Proceed to Payment <ChevronRight size={14} />
                </Button>
              </div>
            </form>
          )}

          {/* STEP 2: Payment Step */}
          {step === 2 && (
            <div className="space-y-6 animate-fade-in">
              <h2 className="font-serif text-lg md:text-xl font-semibold text-brand-dark flex items-center gap-2 mb-2">
                <CreditCard size={18} className="text-brand-accent" /> Payment Method
              </h2>
              <p className="text-xs text-brand-grey mb-6">Transactions are securely processed. Select your preferred checkout option.</p>

              <div className="space-y-3">
                {/* Prepaid Option */}
                {onlinePaymentEnabled ? (
                  <label
                    onClick={() => setPaymentMethod("prepaid")}
                    className={`flex items-center justify-between p-5 rounded-2xl border cursor-pointer transition-all text-left ${
                      paymentMethod === "prepaid" ? "border-brand-dark bg-brand-bg/30 ring-1 ring-brand-dark" : "border-brand-card hover:bg-brand-bg/10"
                    }`}
                  >
                    <div className="flex items-center gap-3 text-left">
                      <input
                        type="radio"
                        name="payment"
                        checked={paymentMethod === "prepaid"}
                        readOnly
                        className="text-brand-dark focus:ring-brand-dark"
                      />
                      <div>
                        <span className="text-xs font-semibold text-brand-dark block">Prepaid (Pay Online)</span>
                        <span className="text-[10px] text-brand-grey">Pay securely using UPI, Credit/Debit Cards, Netbanking, or Wallets</span>
                      </div>
                    </div>
                  </label>
                ) : (
                  <div
                    className="flex items-center justify-between p-5 rounded-2xl border border-dashed border-red-200 bg-red-50/10 opacity-70 text-left cursor-not-allowed"
                  >
                    <div className="flex items-center gap-3 text-left">
                      <input
                        type="radio"
                        disabled
                        checked={false}
                        className="text-brand-grey focus:ring-brand-grey cursor-not-allowed"
                      />
                      <div>
                        <span className="text-xs font-semibold text-brand-grey block line-through">Prepaid (Pay Online)</span>
                        <span className="text-[10px] text-red-500 font-medium block mt-0.5">Online payment method not available</span>
                      </div>
                    </div>
                  </div>
                )}

                {/* COD Option */}
                <label
                  onClick={() => setPaymentMethod("cod")}
                  className={`flex items-center justify-between p-5 rounded-2xl border cursor-pointer transition-all text-left ${
                    paymentMethod === "cod" ? "border-brand-dark bg-brand-bg/30 ring-1 ring-brand-dark" : "border-brand-card hover:bg-brand-bg/10"
                  }`}
                >
                  <div className="flex items-center gap-3 text-left">
                    <input
                      type="radio"
                      name="payment"
                      checked={paymentMethod === "cod"}
                      readOnly
                      className="text-brand-dark focus:ring-brand-dark"
                    />
                    <div>
                      <span className="text-xs font-semibold text-brand-dark block">Postpaid (Cash on Delivery)</span>
                      <span className="text-[10px] text-brand-grey">Pay in cash or digital scan upon delivery</span>
                    </div>
                  </div>
                </label>
              </div>

              {/* Action Buttons */}
              <div className="pt-4 border-t border-brand-card/50 flex justify-between">
                <button
                  onClick={() => setStep(1)}
                  className="text-xs font-semibold text-brand-grey hover:text-brand-dark transition-colors"
                >
                  Back to Shipping
                </button>
                <Button onClick={() => setStep(3)} className="text-xs uppercase tracking-wider px-8 py-3.5 flex items-center gap-1.5">
                  Proceed to Review <ChevronRight size={14} />
                </Button>
              </div>
            </div>
          )}

          {/* STEP 3: Order Review */}
          {step === 3 && (
            <div className="space-y-6 animate-fade-in">
              <h2 className="font-serif text-lg md:text-xl font-semibold text-brand-dark flex items-center gap-2 mb-2">
                <ClipboardList size={18} className="text-brand-accent" /> Review Order Details
              </h2>
              <p className="text-xs text-brand-grey mb-6">Double-check your shipping destination and choice of payment before completing order.</p>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {/* Destination Details */}
                <div className="bg-brand-bg/50 border border-brand-card/40 rounded-2xl p-5 space-y-2">
                  <h4 className="text-[10px] uppercase font-bold tracking-wider text-brand-grey">Shipping Destination</h4>
                  <div className="text-xs text-brand-dark space-y-1">
                    <p className="font-semibold">{name}</p>
                    <p>{address}</p>
                    <p>{city}, {shippingState} - {pincode}</p>
                    <p className="pt-1.5 text-[11px] text-brand-grey font-medium">Phone: {phone}</p>
                  </div>
                  <button onClick={() => setStep(1)} className="text-[10px] text-brand-accent hover:underline block pt-2 font-semibold">
                    Change Address
                  </button>
                </div>

                {/* Payment Option chosen */}
                <div className="bg-brand-bg/50 border border-brand-card/40 rounded-2xl p-5 space-y-2 flex flex-col justify-between">
                  <div>
                    <h4 className="text-[10px] uppercase font-bold tracking-wider text-brand-grey">Payment Mode</h4>
                    <span className="inline-block mt-2 px-3 py-1 bg-brand-dark text-white rounded-full text-[10px] uppercase font-semibold">
                      {paymentMethod.toUpperCase()}
                    </span>
                  </div>
                  <button onClick={() => setStep(2)} className="text-[10px] text-brand-accent hover:underline block pt-2 font-semibold text-left">
                    Change Method
                  </button>
                </div>
              </div>

              {/* Alert box */}
              <div className="p-4 bg-brand-accent/5 border border-brand-accent/20 rounded-2xl text-[11px] text-brand-accent flex items-start gap-2.5">
                <ShieldAlert size={16} className="mt-0.5 flex-shrink-0" />
                <p className="leading-relaxed">By clicking <strong>Place Order</strong>, you agree to our standard shipping & return terms. COD orders require confirmation via SMS link post placement.</p>
              </div>

              {/* Action Buttons */}
              <div className="pt-4 border-t border-brand-card/50 flex justify-between">
                <button
                  onClick={() => setStep(2)}
                  className="text-xs font-semibold text-brand-grey hover:text-brand-dark transition-colors"
                >
                  Back to Payment
                </button>
                <Button onClick={handlePlaceOrder} disabled={isSubmitting} className="text-xs uppercase tracking-wider px-8 py-3.5">
                  {isSubmitting ? "Placing Order..." : "Place Order"}
                </Button>
              </div>
            </div>
          )}
        </div>

        {/* Order Summary Right Sidebar */}
        <div className="lg:col-span-4 bg-white rounded-3xl border border-brand-card/50 shadow-sm p-6 text-left space-y-4 lg:sticky lg:top-24">
          <h3 className="font-serif text-base font-semibold text-brand-dark border-b border-brand-card/50 pb-3">Order Summary</h3>

          {/* Cart items list */}
          <div className="space-y-3 max-h-60 overflow-y-auto divide-y divide-brand-card/30">
            {cart.map((item, idx) => (
              <div key={item.id} className="flex gap-3 py-3 first:pt-0">
                <div className="w-12 h-16 bg-brand-bg rounded-lg p-1 border border-brand-card/25 flex items-center justify-center flex-shrink-0">
                  <img src={item.images[0]} alt="" className="max-h-full object-contain" />
                </div>
                <div className="min-w-0 flex-grow text-left">
                  <h4 className="font-serif text-xs font-semibold text-brand-dark truncate">{item.name}</h4>
                  <span className="text-[10px] text-brand-grey block">{item.netVolume}</span>
                  <div className="flex justify-between items-center mt-1 text-xs">
                    <span className="text-brand-grey">Qty: {item.quantity}</span>
                    <span className="font-bold text-brand-dark">₹{item.price * item.quantity}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>

          {/* Coupon Code Input */}
          <div className="border-t border-brand-card/50 pt-4 space-y-2">
            <h4 className="text-[10px] uppercase font-bold tracking-wider text-brand-grey">Promo Code</h4>
            
            {appliedCoupon ? (
              <div className="flex items-center justify-between p-2.5 bg-brand-green/5 border border-brand-green/20 rounded-xl">
                <div className="flex items-center gap-2">
                  <ShieldCheck size={14} className="text-brand-green" />
                  <div>
                    <span className="text-[11px] font-bold text-brand-dark tracking-wide">{appliedCoupon.code}</span>
                    <p className="text-[9px] text-brand-grey mt-0.5">{appliedCoupon.description}</p>
                  </div>
                </div>
                <button
                  onClick={() => {
                    removeCoupon();
                    setCouponCode("");
                  }}
                  className="text-[9px] font-bold uppercase text-[#c24b4b] hover:underline"
                >
                  Remove
                </button>
              </div>
            ) : (
              <form onSubmit={handleApplyCoupon} className="flex gap-2">
                <input
                  type="text"
                  value={couponCode}
                  onChange={(e) => {
                    setCouponCode(e.target.value.toUpperCase());
                    setCouponError("");
                  }}
                  placeholder="e.g. GLOW10"
                  className="flex-grow p-2 border border-brand-card rounded-xl focus:outline-none focus:border-brand-dark text-xs uppercase"
                />
                <Button
                  type="submit"
                  disabled={validatingCoupon || !couponCode}
                  className="text-[10px] uppercase tracking-wider font-bold py-2 px-4 bg-brand-dark text-white rounded-xl hover:bg-black"
                >
                  {validatingCoupon ? "Validating..." : "Apply"}
                </Button>
              </form>
            )}

            {!appliedCoupon && availableCoupons.length > 0 && (
              <div>
                <button
                  type="button"
                  onClick={() => setShowAvailable(!showAvailable)}
                  className="text-[10px] text-brand-accent hover:underline font-bold transition mt-1 block text-left"
                >
                  {showAvailable ? "Hide Available Coupons" : "View Available Coupons"}
                </button>

                {showAvailable && (
                  <div className="bg-brand-bg rounded-2xl border border-brand-card p-3 space-y-2 mt-2 max-h-48 overflow-y-auto custom-scrollbar">
                    <p className="text-[9px] uppercase font-bold tracking-widest text-brand-grey border-b border-brand-card pb-1">Click to apply coupon</p>
                    {availableCoupons.map((c) => (
                      <div
                        key={c.code}
                        onClick={() => handleSelectAndApplyCoupon(c)}
                        className="p-2.5 bg-white hover:bg-brand-card/45 border border-brand-card/30 rounded-xl cursor-pointer transition text-left space-y-0.5"
                      >
                        <div className="flex justify-between items-center">
                          <span className="text-[11px] font-bold text-brand-dark tracking-wider">{c.code}</span>
                          <span className="text-[9px] font-bold text-brand-green uppercase">
                            {getCouponBadgeText(c)}
                          </span>
                        </div>
                        <p className="text-[9px] text-brand-grey leading-tight">{c.description}</p>
                        {c.min_purchase > 0 && (
                          <p className="text-[8px] text-brand-grey/80">Min spend required: ₹{c.min_purchase}</p>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {couponError && (
              <p className="text-[10px] text-[#c24b4b] font-medium mt-1 leading-snug">
                {couponError}
              </p>
            )}
          </div>

          {/* Price calculations */}
          <div className="space-y-2 border-t border-brand-card/50 pt-4 text-xs text-brand-grey">
            <div className="flex justify-between">
              <span>Subtotal</span>
              <span className="font-semibold text-brand-dark">₹{cartTotal}</span>
            </div>
            {discountAmount > 0 && (
              <div className="flex justify-between text-brand-green font-medium">
                <span>Discount ({appliedCoupon?.code})</span>
                <span>-₹{discountAmount}</span>
              </div>
            )}
            <div className="flex justify-between">
              <span>Shipping</span>
              <span className="font-semibold text-brand-green">FREE</span>
            </div>
            <div className="flex justify-between border-t border-brand-card/30 pt-3 text-sm font-semibold text-brand-dark">
              <span className="font-serif">Grand Total</span>
              <span>₹{grandTotal}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
export default CheckoutPage;
