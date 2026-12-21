import type { Address, Order, Product } from "@/types";
import type { AddressFormData } from "@/components/address/address-form";

/** The API uses snake_case; the frontend stores and components use camelCase. */

export function fromApiAddress(raw: any): Address {
  return {
    id: raw.id,
    userId: raw.user_id,
    name: raw.name,
    latitude: raw.latitude,
    longitude: raw.longitude,
    photoUrl: raw.photo_url ?? undefined,
    landmark: raw.landmark,
    instructions: raw.instructions ?? undefined,
    neighborhood: raw.neighborhood ?? undefined,
    isDefault: raw.is_default ?? false,
    createdAt: raw.created_at,
    addressType: raw.address_type ?? "house",
    apartmentName: raw.apartment_name ?? undefined,
    gateColour: raw.gate_colour ?? undefined,
    floorLevel: raw.floor_level ?? undefined,
    turnInstructions: raw.turn_instructions ?? undefined,
    leaveAtNeighbour: raw.leave_at_neighbour ?? false,
    neighbourName: raw.neighbour_name ?? undefined,
    callBeforeDelivery: raw.call_before_delivery ?? false,
    specialNotes: raw.special_notes ?? undefined,
    nearestStage: raw.nearest_stage ?? undefined,
    plusCode: raw.plus_code ?? undefined,
    voiceNoteUrl: raw.voice_note_url ?? undefined,
  } as Address;
}

export function toApiAddress(data: AddressFormData): Record<string, unknown> {
  return {
    name: data.name,
    latitude: data.latitude,
    longitude: data.longitude,
    landmark: data.landmark,
    photo_url: data.photoUrl || null,
    instructions: data.instructions || null,
    neighborhood: data.neighborhood || null,
    is_default: data.isDefault,
    address_type: data.addressType || "house",
    apartment_name: data.apartmentName || null,
    gate_colour: data.gateColour || null,
    floor_level: data.floorLevel || null,
    turn_instructions: (data.turnInstructions || []).map((item) => ({
      turn_number: item.turnNumber,
      direction: item.direction,
      at_landmark: item.atLandmark,
    })),
    leave_at_neighbour: data.leaveAtNeighbour || false,
    neighbour_name: data.neighbourName || null,
    call_before_delivery: data.callBeforeDelivery || false,
    special_notes: data.specialNotes || null,
    nearest_stage: data.nearestStage || null,
    plus_code: data.plusCode || null,
    voice_note_url: data.voiceNoteUrl || null,
  };
}

export function fromApiProduct(raw: any): Product {
  return {
    id: raw.id,
    sellerId: raw.seller_id,
    sellerName: raw.seller_name ?? "",
    name: raw.name,
    description: raw.description ?? undefined,
    price: raw.price,
    originalPrice: raw.original_price ?? undefined,
    imageUrl: raw.image_url ?? undefined,
    category: raw.category ?? "",
    stock: raw.stock ?? 0,
    unit: raw.unit ?? "each",
    rating: raw.rating ?? undefined,
    reviewCount: raw.review_count ?? undefined,
  };
}

export function fromApiOrder(raw: any): Order {
  return {
    id: raw.id,
    userId: raw.user_id,
    sellerId: raw.seller_id,
    sellerName: raw.seller_name ?? "",
    items: (raw.items || []).map((item: any) => ({
      id: item.id,
      productId: item.product_id,
      productName: item.product_name,
      price: item.price,
      quantity: item.quantity,
      total: item.total,
    })),
    address: fromApiAddress(raw.address),
    status: raw.status,
    payment_status: raw.payment_status ?? "pending",
    subtotal: raw.subtotal,
    deliveryFee: raw.delivery_fee ?? 0,
    total: raw.total,
    riderId: raw.rider_id ?? undefined,
    riderName: raw.rider_name ?? undefined,
    createdAt: raw.created_at,
    estimatedDelivery: raw.estimated_delivery ?? undefined,
  };
}
