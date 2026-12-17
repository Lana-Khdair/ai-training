import {
  createContext,
  useState,
  useContext,
} from "react";

const CartContext = createContext(null);

export function CartProvider({ children }) {
  const [cartItems, setCartItems] = useState([]);

  const addToCart = (item) => {
    setCartItems((previous) => [
      ...previous,
      {
        ...item,
        cartId: `${Date.now()}-${Math.random().toString(36).slice(2)}`,
      },
    ]);
  };

  const removeFromCart = (cartId) => {
    setCartItems((previous) =>
      previous.filter((item) => item.cartId !== cartId)
    );
  };

  const updateQuantity = (cartId, quantity) => {
    if (quantity < 1 || quantity > 50) return;

    setCartItems((previous) =>
      previous.map((item) =>
        item.cartId === cartId
          ? { ...item, quantity }
          : item
      )
    );
  };

  const clearCart = () => {
    setCartItems([]);
  };

  const cartCount = cartItems.reduce(
    (total, item) => total + item.quantity,
    0
  );

  const totalPrice = cartItems.reduce(
    (total, item) =>
      total + item.unitPriceCents * item.quantity,
    0
  ) / 100;

  return (
    <CartContext.Provider
      value={{
        cartItems,
        addToCart,
        removeFromCart,
        updateQuantity,
        clearCart,
        cartCount,
        totalPrice,
      }}
    >
      {children}
    </CartContext.Provider>
  );
}

export function useCart() {
  return useContext(CartContext);
}