"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowLeft,
  Check,
  CreditCard,
  Loader2,
  MapPin,
  Phone,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import { useCartStore } from "@/stores/cart";
import { useAuthStore, useLocationStore } from "@/stores/auth";
import { api } from "@/lib/api";
import { toast } from "sonner";

type CheckoutState = {
  orderId: string;
  checkoutRequestId: string;
  amount: number;
};

export default function CheckoutPage() {
  const router = useRouter();
  const { items, getSubtotal, clearCart } = useCartStore();
  const { currentAddress, setCurrentAddress, setAddresses } = useLocationStore();
  const { user, token } = useAuthStore();

  const [isLoading, setIsLoading] = useState(false);
  const [selectedAddress, setSelectedAddress] = useState(currentAddress?.id || "");
  const [paymentMethod, setPaymentMethod] = useState("mpesa");
  const [phoneNumber, setPhoneNumber] = useState(() => {
    const phone = user?.phone || "";
    return phone.startsWith("254") ? `0${phone.slice(2)}` : phone;
  });
  const [pendingOrderId, setPendingOrderId] = useState<string | null>(null);
  const [checkout, setCheckout] = useState<CheckoutState | null>(null);
  const [paymentMessage, setPaymentMessage] = useState<string | null>(null);

  // Load real addresses from the API. The store may be empty on a fresh clone.
  useEffect(() => {
    if (!token) return;
    let active = true;
    api.addresses
      .list(token)
      .then((data) => {
        if (!active) return;
        const list = data;
        setAddresses(list);
        const chosen =
          list.find((address) => address.id === selectedAddress) ||
          list.find((address) => address.isDefault) ||
          list[0];
        if (chosen) {
          setSelectedAddress(chosen.id);
          setCurrentAddress(chosen);
        }
      })
      .catch(() => {
        // Keep the existing selection; the user can still choose an address.
      });
    return () => {
      active = false;
    };
  }, [token, selectedAddress, setAddresses, setCurrentAddress]);

  const subtotal = getSubtotal();
  const deliveryFee = items.length > 0 ? 50 : 0;
  const total = subtotal + deliveryFee;

  const startPayment = async (orderId: string, phone: string) => {
    if (!token) return;
    setIsLoading(true);
    setPaymentMessage(null);
    try {
      const result = await api.payments.initiate(token, {
        orderId,
        phoneNumber: phone,
      });
      setCheckout({
        orderId,
        checkoutRequestId: result.checkoutRequestId,
        amount: result.amount,
      });
      toast.success("STK push sent — check your phone to confirm");
    } catch (error) {
      setPaymentMessage(
        error instanceof Error ? error.message : "Could not start payment"
      );
    } finally {
      setIsLoading(false);
    }
  };

  const handlePlaceOrder = async () => {
    if (!token) {
      toast.error("Please log in to checkout");
      router.push("/login");
      return;
    }
    if (!selectedAddress) {
      toast.error("Please select a delivery address");
      return;
    }
    if (items.length === 0) {
      toast.error("Your cart is empty");
      return;
    }
    if (!/^(?:07|01)\d{8}$/.test(phoneNumber)) {
      toast.error("Enter a valid M-Pesa phone number (e.g. 0708374149)");
      return;
    }

    setIsLoading(true);
    try {
      const order = await api.orders.create(token, {
        address_id: selectedAddress,
        payment_method: paymentMethod,
        items: items.map((item) => ({
          product_id: item.product.id,
          quantity: item.quantity,
        })),
      });
      setPendingOrderId(order.id);
      clearCart();
      await startPayment(order.id, phoneNumber);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Could not place order");
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    if (!checkout || !token) return;

    let active = true;

    const poll = async () => {
      try {
        const status = await api.payments.gatewayStatus(
          token,
          checkout.checkoutRequestId
        );
        if (!active) return;
        if (status.paymentStatus === "success") {
          clearInterval(timer);
          toast.success("Payment received");
          router.push(`/orders/${checkout.orderId}`);
        } else if (status.paymentStatus === "failed") {
          clearInterval(timer);
          setPaymentMessage(status.failureReason || "Payment failed. Please retry.");
        }
      } catch {
        // Transient gateway error — keep polling.
      }
    };

    const timer = setInterval(poll, 4000);
    poll();
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [checkout, token, router]);

  if (checkout) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background p-4">
        <Card className="w-full max-w-md">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Loader2 className="h-5 w-5 animate-spin text-primary" />
              Waiting for M-Pesa payment
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <p className="text-muted-foreground">
              A prompt was sent to <strong>{phoneNumber}</strong>. Enter your M-Pesa
              PIN on your phone to confirm KES {checkout.amount.toLocaleString()}.
            </p>
            <div className="rounded-lg bg-muted p-3">
              <p className="text-xs text-muted-foreground">Order</p>
              <p className="font-medium">{checkout.orderId}</p>
              <p className="mt-2 text-xs text-muted-foreground">Reference</p>
              <p className="font-medium">DLV-ORD-{checkout.orderId}</p>
            </div>
            {paymentMessage && (
              <p className="text-sm text-destructive">{paymentMessage}</p>
            )}
          </CardContent>
          <CardFooter className="flex flex-col gap-2">
            <Button
              variant="outline"
              className="w-full"
              onClick={() => startPayment(checkout.orderId, phoneNumber)}
              disabled={isLoading}
            >
              {isLoading ? "Retrying..." : "Resend STK prompt"}
            </Button>
            <Link href={`/orders/${checkout.orderId}`} className="w-full">
              <Button variant="ghost" className="w-full">
                View order
              </Button>
            </Link>
          </CardFooter>
        </Card>
      </div>
    );
  }

  if (items.length === 0 && !pendingOrderId) {
    return (
      <div className="flex min-h-[70vh] flex-col items-center justify-center p-4 text-center">
        <h2 className="text-xl font-bold">Your cart is empty</h2>
        <p className="mt-1 text-sm text-muted-foreground">
          Add items before checking out
        </p>
        <Link href="/" className="mt-4">
          <Button>Browse Groceries</Button>
        </Link>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background">
      <header className="sticky top-0 z-50 flex h-14 items-center gap-4 border-b bg-background px-4">
        <Link href="/cart">
          <Button variant="ghost" size="icon">
            <ArrowLeft className="h-5 w-5" />
          </Button>
        </Link>
        <h1 className="flex-1 text-lg font-semibold">Checkout</h1>
      </header>

      <div className="space-y-4 p-4">
        <section>
          <h2 className="mb-3 text-sm font-semibold uppercase text-muted-foreground">
            Delivery Address
          </h2>
          <Card
            className={`cursor-pointer transition-all ${
              selectedAddress ? "border-primary bg-primary/5" : ""
            }`}
            onClick={() => router.push("/addresses?select=true")}
          >
            <CardContent className="flex items-center gap-4 p-4">
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10">
                <MapPin className="h-5 w-5 text-primary" />
              </div>
              <div className="flex-1">
                {currentAddress ? (
                  <>
                    <h4 className="font-medium">{currentAddress.name}</h4>
                    <p className="text-sm text-muted-foreground">
                      {currentAddress.landmark}
                      {currentAddress.neighborhood && `, ${currentAddress.neighborhood}`}
                    </p>
                  </>
                ) : (
                  <h4 className="font-medium text-muted-foreground">
                    Add delivery address
                  </h4>
                )}
              </div>
              <span className="text-xs text-primary">Change</span>
            </CardContent>
          </Card>
        </section>

        <section>
          <h2 className="mb-3 text-sm font-semibold uppercase text-muted-foreground">
            Payment Method
          </h2>
          <RadioGroup value={paymentMethod} onValueChange={setPaymentMethod}>
            <Card
              className={`mb-2 cursor-pointer ${
                paymentMethod === "mpesa" ? "border-primary bg-primary/5" : ""
              }`}
            >
              <CardContent className="flex items-center gap-4 p-4">
                <RadioGroupItem value="mpesa" />
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-green-500/10">
                  <Phone className="h-5 w-5 text-green-600" />
                </div>
                <div className="flex-1">
                  <h4 className="font-medium">M-Pesa</h4>
                  <p className="text-sm text-muted-foreground">
                    Pay with M-Pesa mobile money
                  </p>
                </div>
                <Check
                  className={`h-5 w-5 ${
                    paymentMethod === "mpesa" ? "text-primary" : "text-transparent"
                  }`}
                />
              </CardContent>
            </Card>

            <Card className="cursor-not-allowed opacity-50">
              <CardContent className="flex items-center gap-4 p-4">
                <RadioGroupItem value="card" disabled />
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-blue-500/10">
                  <CreditCard className="h-5 w-5 text-blue-600" />
                </div>
                <div className="flex-1">
                  <h4 className="font-medium">Card</h4>
                  <p className="text-sm text-muted-foreground">Coming soon</p>
                </div>
              </CardContent>
            </Card>
          </RadioGroup>

          {paymentMethod === "mpesa" && (
            <div className="mt-3 space-y-2">
              <Label htmlFor="phoneNumber">M-Pesa phone number</Label>
              <Input
                id="phoneNumber"
                inputMode="tel"
                placeholder="0708374149"
                value={phoneNumber}
                onChange={(event) => setPhoneNumber(event.target.value)}
              />
              <p className="text-xs text-muted-foreground">
                You will get an STK push on this number.
              </p>
            </div>
          )}
        </section>

        <section>
          <h2 className="mb-3 text-sm font-semibold uppercase text-muted-foreground">
            Order Summary
          </h2>
          <Card>
            <CardContent className="divide-y p-0">
              {items.map((item) => (
                <div key={item.product.id} className="flex items-center justify-between p-3">
                  <div className="flex items-center gap-3">
                    <span className="text-sm font-medium">{item.quantity}x</span>
                    <span className="text-sm">{item.product.name}</span>
                  </div>
                  <span className="text-sm font-medium">
                    KES {(item.product.price * item.quantity).toLocaleString()}
                  </span>
                </div>
              ))}
            </CardContent>
            <CardFooter className="flex flex-col gap-2 p-4">
              <div className="flex w-full justify-between text-sm">
                <span className="text-muted-foreground">Subtotal</span>
                <span>KES {subtotal.toLocaleString()}</span>
              </div>
              <div className="flex w-full justify-between text-sm">
                <span className="text-muted-foreground">Delivery Fee</span>
                <span>KES {deliveryFee.toLocaleString()}</span>
              </div>
              <Separator />
              <div className="flex w-full justify-between font-semibold">
                <span>Total</span>
                <span>KES {total.toLocaleString()}</span>
              </div>
            </CardFooter>
          </Card>
        </section>
      </div>

      <div className="fixed bottom-0 left-0 right-0 border-t bg-background p-4">
        <Button
          className="w-full"
          size="lg"
          onClick={handlePlaceOrder}
          disabled={isLoading || !selectedAddress}
        >
          {isLoading
            ? "Processing..."
            : `Pay with M-Pesa - KES ${total.toLocaleString()}`}
        </Button>
      </div>
    </div>
  );
}
