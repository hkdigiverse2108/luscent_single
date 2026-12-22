import React, { createContext, useContext, useReducer, useEffect, useState, useMemo } from "react";
import { API_URL } from "../config";
import { evaluateCoupon } from "../utils/couponUtils";

const CartContext = createContext(null);

const cartReducer = (state, action) => {
  switch (action.type) {
    case "ADD_TO_CART": {
      const { product, quantity } = action.payload;
      const existingItemIndex = state.items.findIndex(item => item.id === product.id);

      if (existingItemIndex > -1) {
        const newItems = [...state.items];
        let newQty = newItems[existingItemIndex].quantity + quantity;
        if (product.available_stock !== undefined && newQty > product.available_stock) {
          newQty = product.available_stock;
        }
        newItems[existingItemIndex].quantity = newQty;
        return { ...state, items: newItems };
      }

      let newQty = quantity;
      if (product.available_stock !== undefined && newQty > product.available_stock) {
        newQty = product.available_stock;
      }

      return {
        ...state,
        items: [...state.items, { ...product, quantity: newQty }]
      };
    }
    case "REMOVE_FROM_CART":
      return {
        ...state,
        items: state.items.filter(item => item.id !== action.payload)
      };
    case "UPDATE_QTY": {
      const { productId, quantity } = action.payload;
      if (quantity <= 0) {
        return {
          ...state,
          items: state.items.filter(item => item.id !== productId)
        };
      }
      return {
        ...state,
        items: state.items.map(item => {
          if (item.id === productId) {
            let newQty = quantity;
            if (item.available_stock !== undefined && newQty > item.available_stock) {
              newQty = item.available_stock;
            }
            return { ...item, quantity: newQty };
          }
          return item;
        })
      };
    }
    case "CLEAR_CART":
      return { ...state, items: [] };
    default:
      return state;
  }
};

const getInitialCartState = () => {
  try {
    const saved = localStorage.getItem("luscent_cart");
    return saved ? JSON.parse(saved) : { items: [] };
  } catch {
    return { items: [] };
  }
};

const getInitialAppliedCoupon = () => {
  try {
    const saved = localStorage.getItem("luscent_applied_coupon");
    return saved ? JSON.parse(saved) : null;
  } catch {
    return null;
  }
};

export const CartProvider = ({ children }) => {
  const [state, dispatch] = useReducer(cartReducer, null, getInitialCartState);
  const [availableCoupons, setAvailableCoupons] = useState([]);
  const [appliedCoupon, setAppliedCoupon] = useState(getInitialAppliedCoupon);
  const [couponError, setCouponError] = useState("");
  const [validatingCoupon, setValidatingCoupon] = useState(false);

  useEffect(() => {
    localStorage.setItem("luscent_cart", JSON.stringify(state));
  }, [state]);

  useEffect(() => {
    if (appliedCoupon) {
      localStorage.setItem("luscent_applied_coupon", JSON.stringify(appliedCoupon));
    } else {
      localStorage.removeItem("luscent_applied_coupon");
    }
  }, [appliedCoupon]);

  const fetchAvailableCoupons = async () => {
    try {
      const res = await fetch(`${API_URL}/api/coupons`, { cache: "no-store" });
      if (res.ok) {
        const data = await res.json();
        setAvailableCoupons(Array.isArray(data) ? data : []);
      }
    } catch {
      // ignore background fetch error
    }
  };

  useEffect(() => {
    fetchAvailableCoupons();
  }, []);

  const [toast, setToast] = useState(null);

  // Fire-and-forget: log add-to-cart activity for the admin panel
  const trackCartEvent = (product, quantity) => {
    const token = localStorage.getItem("luscent_token");
    fetch(`${API_URL}/api/cart-events`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(token ? { "Authorization": `Bearer ${token}` } : {})
      },
      body: JSON.stringify({
        product_id: String(product.id),
        product_name: product.name || String(product.id),
        quantity
      })
    }).catch(() => {});
  };

  const addToCart = (product, quantity = 1) => {
    dispatch({ type: "ADD_TO_CART", payload: { product, quantity } });
    setToast({
      id: Date.now(),
      product,
      quantity
    });
    trackCartEvent(product, quantity);
  };

  const removeFromCart = (productId) => {
    dispatch({ type: "REMOVE_FROM_CART", payload: productId });
  };

  const updateQty = (productId, quantity) => {
    dispatch({ type: "UPDATE_QTY", payload: { productId, quantity } });
  };

  const clearCart = () => {
    dispatch({ type: "CLEAR_CART" });
    setAppliedCoupon(null);
    setCouponError("");
  };

  const cartCount = state.items.reduce((acc, item) => acc + item.quantity, 0);
  
  const cartTotal = state.items.reduce((acc, item) => acc + item.price * item.quantity, 0);

  // Re-evaluate applied coupon whenever cart changes
  const appliedEval = useMemo(
    () => evaluateCoupon(appliedCoupon, state.items, cartTotal),
    [appliedCoupon, state.items, cartTotal]
  );

  useEffect(() => {
    if (appliedCoupon && !appliedEval.eligible) {
      setAppliedCoupon(null);
    }
  }, [appliedCoupon, appliedEval.eligible]);

  const discountAmount = appliedEval.eligible ? appliedEval.discount : 0;
  const finalTotal = Math.max(0, cartTotal - discountAmount);

  const applyCoupon = async (codeOrCoupon) => {
    setValidatingCoupon(true);
    setCouponError("");
    try {
      let couponObj = null;
      if (typeof codeOrCoupon === "string") {
        const cleanCode = codeOrCoupon.trim().toUpperCase();
        if (!cleanCode) return false;
        const res = await fetch(`${API_URL}/api/coupons/${encodeURIComponent(cleanCode)}`);
        if (!res.ok) {
          const errData = await res.json().catch(() => ({}));
          throw new Error(errData.detail || "Invalid coupon code");
        }
        couponObj = await res.json();
      } else {
        couponObj = codeOrCoupon;
      }

      const evaluation = evaluateCoupon(couponObj, state.items, cartTotal);
      if (!evaluation.eligible) {
        throw new Error(evaluation.reason || "Coupon conditions are not met.");
      }

      setAppliedCoupon(couponObj);
      setCouponError("");
      return true;
    } catch (err) {
      setCouponError(err.message || "Could not apply coupon.");
      return false;
    } finally {
      setValidatingCoupon(false);
    }
  };

  const removeCoupon = () => {
    setAppliedCoupon(null);
    setCouponError("");
  };

  return (
    <CartContext.Provider
      value={{
        cart: state.items,
        cartCount,
        cartTotal,
        discountAmount,
        finalTotal,
        availableCoupons,
        appliedCoupon,
        couponError,
        setCouponError,
        validatingCoupon,
        applyCoupon,
        removeCoupon,
        fetchAvailableCoupons,
        addToCart,
        removeFromCart,
        updateQty,
        clearCart,
        toast,
        setToast
      }}
    >
      {children}
    </CartContext.Provider>
  );
};

export const useCart = () => {
  const context = useContext(CartContext);
  if (!context) {
    throw new Error("useCart must be used within a CartProvider");
  }
  return context;
};
