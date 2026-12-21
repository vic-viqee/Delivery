"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Plus, MapPin } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { AddressCard, AddressForm } from "@/components/address/address-form";
import type { AddressFormData } from "@/components/address/address-form";
import { useAuthStore, useLocationStore } from "@/stores/auth";
import { toApiAddress } from "@/lib/mappers";
import { api } from "@/lib/api";
import type { Address } from "@/types";
import { toast } from "sonner";

export default function AddressesPage() {
  const router = useRouter();
  const { token } = useAuthStore();
  const { currentAddress, setCurrentAddress } = useLocationStore();

  const [addresses, setAddresses] = useState<Address[]>([]);
  const [loading, setLoading] = useState(true);
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [editingAddress, setEditingAddress] = useState<Address | null>(null);
  const [isSaving, setIsSaving] = useState(false);

  useEffect(() => {
    if (!token) {
      router.push("/login");
      return;
    }

    let active = true;
    setLoading(true);
    api
      .addresses
      .list(token)
      .then((data) => {
        if (!active) return;
        setAddresses(data);
      })
      .catch((error: Error) => toast.error(error.message || "Could not load addresses"))
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [token, router]);

  const handleSaveAddress = async (data: AddressFormData) => {
    if (!token) return;
    setIsSaving(true);
    try {
      const payload = toApiAddress(data);
      if (editingAddress) {
        const updated = await api.addresses.update(token, editingAddress.id, payload);
        setAddresses((previous) =>
          previous.map((address) => (address.id === updated.id ? updated : address))
        );
        if (currentAddress?.id === updated.id) setCurrentAddress(updated);
        toast.success("Address updated successfully");
      } else {
        const created = await api.addresses.create(token, payload);
        setAddresses((previous) => [...previous, created]);
        if (!currentAddress) setCurrentAddress(created);
        toast.success("Address added successfully");
      }
      setIsDialogOpen(false);
      setEditingAddress(null);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Could not save address");
    } finally {
      setIsSaving(false);
    }
  };

  const handleEdit = (address: Address) => {
    setEditingAddress(address);
    setIsDialogOpen(true);
  };

  const handleDelete = async (id: string) => {
    if (!token) return;
    try {
      await api.addresses.delete(token, id);
      setAddresses((previous) => previous.filter((address) => address.id !== id));
      if (currentAddress?.id === id) setCurrentAddress(null);
      toast.success("Address deleted");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Could not delete address");
    }
  };

  const handleSelectAddress = (address: Address) => {
    setCurrentAddress(address);
    toast.success(`Selected "${address.name}" as delivery address`);
  };

  if (loading) {
    return <div className="p-4 text-sm text-muted-foreground">Loading addresses…</div>;
  }

  return (
    <div className="space-y-4 p-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-bold">My Addresses</h1>
        <Dialog
          open={isDialogOpen}
          onOpenChange={(open) => {
            setIsDialogOpen(open);
            if (!open) setEditingAddress(null);
          }}
        >
          <DialogTrigger>
            <Button size="sm">
              <Plus className="mr-1 h-4 w-4" />
              Add Address
            </Button>
          </DialogTrigger>
          <DialogContent className="max-h-[80vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle>
                {editingAddress ? "Edit Address" : "Add New Address"}
              </DialogTitle>
            </DialogHeader>
            <AddressForm
              initialData={editingAddress || undefined}
              onSubmit={handleSaveAddress}
              isLoading={isSaving}
              onCancel={() => {
                setIsDialogOpen(false);
                setEditingAddress(null);
              }}
            />
          </DialogContent>
        </Dialog>
      </div>

      {addresses.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-12 text-center">
          <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-muted">
            <MapPin className="h-8 w-8 text-muted-foreground" />
          </div>
          <h3 className="font-semibold">No addresses saved</h3>
          <p className="mt-1 text-sm text-muted-foreground">
            Add your first address to get started
          </p>
          <Button className="mt-4" onClick={() => setIsDialogOpen(true)}>
            <Plus className="mr-1 h-4 w-4" />
            Add Address
          </Button>
        </div>
      ) : (
        <div className="space-y-3">
          {addresses.map((address) => (
            <AddressCard
              key={address.id}
              address={address}
              isSelected={currentAddress?.id === address.id}
              onSelect={() => handleSelectAddress(address)}
              onEdit={() => handleEdit(address)}
              onDelete={() => handleDelete(address.id)}
            />
          ))}
        </div>
      )}

      {addresses.length > 0 && (
        <Card>
          <CardContent className="p-4 text-xs text-muted-foreground">
            Selected: {currentAddress ? currentAddress.name : "none"}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
