async function updateCart(productId, change) {
  const res = await fetch("/api/cart/update", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ product_id: productId, change: change })
  });

  if (res.status === 401) {
    window.location.href = "/login";
    return;
  }

  const data = await res.json();
  const actionBox = document.getElementById(`action-${productId}`);

  if (actionBox) {
    if (data.quantity > 0) {
      actionBox.innerHTML = `
        <div class="qty-control">
          <button onclick="updateCart(${productId}, -1)">−</button>
          <span>${data.quantity}</span>
          <button onclick="updateCart(${productId}, 1)">+</button>
        </div>
      `;
    } else {
      actionBox.innerHTML = `
        <button class="add-btn" onclick="updateCart(${productId}, 1)">ADD +</button>
      `;
    }
  }

  // Update sticky bottom cart bar
  const cartBar = document.getElementById("sticky-cart");
  const cartText = document.getElementById("sticky-cart-text");
  if (cartBar && cartText) {
    if (data.count > 0) {
      cartBar.classList.remove("hidden");
      cartText.textContent = `${data.count} item(s) • ₹${data.total.toFixed(0)}`;
    } else {
      cartBar.classList.add("hidden");
    }
  }
}