/**
 * Evaluates a coupon against the current cart items and subtotal.
 * For `buy_x_get_y` coupons:
 * - If `target_product_id` is set, only units of that product qualify.
 * - Otherwise, all units in the cart qualify, and the lowest-priced unit(s)
 *   are discounted so the customer pays for the higher-priced product(s).
 */
export const evaluateCoupon = (coupon, cart = [], cartTotal = 0) => {
  if (!coupon) {
    return {
      eligible: false,
      discount: 0,
      reason: "",
      headline: "",
      subtext: ""
    };
  }

  if (!cart || cart.length === 0) {
    return {
      eligible: false,
      discount: 0,
      reason: "Your cart is empty.",
      headline: getCouponHeadline(coupon),
      subtext: "Add items to your cart to use this offer."
    };
  }

  const headline = getCouponHeadline(coupon);

  if (coupon.min_purchase && cartTotal < coupon.min_purchase) {
    const remaining = Math.ceil(coupon.min_purchase - cartTotal);
    const reason = `Minimum spend of ₹${coupon.min_purchase} required (add ₹${remaining} more).`;
    return {
      eligible: false,
      discount: 0,
      reason,
      headline,
      subtext: `Add ₹${remaining} more to unlock this offer`
    };
  }

  if (coupon.discount_type === "percent") {
    const discount = Math.round((cartTotal * (Number(coupon.value) || 0)) / 100);
    return {
      eligible: discount > 0,
      discount,
      reason: discount > 0 ? "" : "Coupon discount is ₹0.",
      headline,
      subtext: `Save ₹${discount} with this offer`
    };
  }

  if (coupon.discount_type === "fixed") {
    const discount = Math.min(Number(coupon.value) || 0, cartTotal);
    return {
      eligible: discount > 0,
      discount: Math.round(discount),
      reason: discount > 0 ? "" : "Coupon discount is ₹0.",
      headline,
      subtext: `Save ₹${Math.round(discount)} with this offer`
    };
  }

  if (coupon.discount_type === "buy_x_get_y") {
    const buyQty = Math.max(1, parseInt(coupon.buy_qty, 10) || 1);
    const getQty = Math.max(1, parseInt(coupon.get_qty, 10) || 1);
    const groupSize = buyQty + getQty;

    // Determine eligible product IDs:
    // 1. Multi-product list (`eligible_product_ids`) if non-empty
    // 2. Legacy single `target_product_id` if set
    // 3. Empty => applies to ALL products in cart
    const multiIds = Array.isArray(coupon.eligible_product_ids)
      ? coupon.eligible_product_ids.filter(Boolean).map(String)
      : [];
    const eligibleIds =
      multiIds.length > 0
        ? multiIds
        : coupon.target_product_id
          ? [String(coupon.target_product_id)]
          : [];

    const qualifyingItems =
      eligibleIds.length > 0
        ? cart.filter((item) => eligibleIds.includes(String(item.id)))
        : cart;

    const totalQty = qualifyingItems.reduce((sum, item) => sum + (item.quantity || 0), 0);

    if (totalQty < groupSize) {
      const needed = groupSize - totalQty;
      let reason;
      if (eligibleIds.length === 1) {
        const prodName = qualifyingItems[0]?.name || eligibleIds[0];
        reason = `Add ${needed} more '${prodName}' (need ${groupSize} total) to qualify.`;
      } else if (eligibleIds.length > 1) {
        reason = `Add ${needed} more eligible item${needed > 1 ? "s" : ""} (need ${groupSize} total) to unlock this offer`;
      } else {
        reason = `Add ${needed} more item${needed > 1 ? "s" : ""} to unlock this offer`;
      }
      return {
        eligible: false,
        discount: 0,
        reason,
        headline,
        subtext: reason
      };
    }

    const sets = Math.floor(totalQty / groupSize);
    const freeCount = sets * getQty;

    // Expand all qualifying unit prices and sort ascending so cheapest unit(s) are free
    // and higher-priced product(s) remain paid.
    const unitPrices = [];
    for (const item of qualifyingItems) {
      const unitPrice = Number(item.price) || 0;
      const qty = item.quantity || 0;
      for (let i = 0; i < qty; i++) {
        unitPrices.push(unitPrice);
      }
    }
    unitPrices.sort((a, b) => a - b);

    const discount = Math.round(
      unitPrices.slice(0, freeCount).reduce((sum, p) => sum + p, 0)
    );

    return {
      eligible: discount > 0,
      discount,
      reason: "",
      headline,
      subtext: `Save ₹${discount} with this offer`
    };
  }

  return {
    eligible: false,
    discount: 0,
    reason: "Unsupported coupon type.",
    headline,
    subtext: coupon.description || ""
  };
};

export const getCouponHeadline = (coupon) => {
  if (!coupon) return "";
  if (coupon.discount_type === "buy_x_get_y") {
    const buyQty = Math.max(1, parseInt(coupon.buy_qty, 10) || 1);
    const getQty = Math.max(1, parseInt(coupon.get_qty, 10) || 1);
    return `Buy ${buyQty} Get ${getQty} FREE`;
  }
  if (coupon.discount_type === "percent") {
    return `${coupon.value}% OFF`;
  }
  if (coupon.discount_type === "fixed") {
    return `Flat ₹${coupon.value} OFF`;
  }
  return coupon.code;
};

export const getCouponBadgeText = (coupon) => {
  if (!coupon) return "";
  if (coupon.discount_type === "buy_x_get_y") {
    const buyQty = Math.max(1, parseInt(coupon.buy_qty, 10) || 1);
    const getQty = Math.max(1, parseInt(coupon.get_qty, 10) || 1);
    return `B${buyQty}G${getQty} Free`;
  }
  if (coupon.discount_type === "percent") {
    return `${coupon.value}% Off`;
  }
  if (coupon.discount_type === "fixed") {
    return `Flat ₹${coupon.value} Off`;
  }
  return "";
};
