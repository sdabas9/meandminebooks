"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import api from "@/lib/api";

interface Coupon {
  id: string;
  code: string;
  used: boolean;
  used_by: string | null;
  book_id: string | null;
  created_at: string;
  used_at: string | null;
}

export default function CouponsPage() {
  const [coupons, setCoupons] = useState<Coupon[]>([]);
  const [count, setCount] = useState("5");
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);

  async function fetchCoupons() {
    setLoading(true);
    try {
      const resp = await api.get<Coupon[]>("/admin/coupons");
      setCoupons(resp.data);
    } catch (err) {
      console.error("Failed to fetch coupons:", err);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchCoupons();
  }, []);

  async function handleGenerate() {
    const n = parseInt(count);
    if (!n || n < 1 || n > 100) return;
    setGenerating(true);
    try {
      await api.post("/admin/coupons", { count: n });
      await fetchCoupons();
    } catch (err) {
      console.error("Failed to generate coupons:", err);
    } finally {
      setGenerating(false);
    }
  }

  async function handleDelete(couponId: string) {
    try {
      await api.delete(`/admin/coupons/${couponId}`);
      setCoupons((prev) => prev.filter((c) => c.id !== couponId));
    } catch (err) {
      console.error("Failed to delete coupon:", err);
    }
  }

  const unusedCount = coupons.filter((c) => !c.used).length;
  const usedCount = coupons.filter((c) => c.used).length;

  return (
    <div>
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Coupon Codes</h1>
          <p className="text-sm text-muted-foreground mt-1">
            {coupons.length} total &middot; {unusedCount} available &middot; {usedCount} used
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Input
            type="number"
            min={1}
            max={100}
            value={count}
            onChange={(e) => setCount(e.target.value)}
            className="w-20"
          />
          <Button onClick={handleGenerate} disabled={generating}>
            {generating ? "Generating..." : "Generate Codes"}
          </Button>
        </div>
      </div>

      {loading ? (
        <p className="text-muted-foreground">Loading coupons...</p>
      ) : coupons.length === 0 ? (
        <p className="text-muted-foreground">No coupons yet. Generate some above.</p>
      ) : (
        <div className="rounded-md border">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b bg-muted/50">
                <th className="px-4 py-3 text-left font-medium">Code</th>
                <th className="px-4 py-3 text-left font-medium">Status</th>
                <th className="px-4 py-3 text-left font-medium">Used By</th>
                <th className="px-4 py-3 text-left font-medium">Date</th>
                <th className="px-4 py-3 text-right font-medium">Actions</th>
              </tr>
            </thead>
            <tbody>
              {coupons.map((coupon) => (
                <tr key={coupon.id} className="border-b last:border-0">
                  <td className="px-4 py-3 font-mono font-semibold">{coupon.code}</td>
                  <td className="px-4 py-3">
                    <span
                      className={`inline-block rounded-full px-2 py-0.5 text-xs font-medium ${
                        coupon.used
                          ? "bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400"
                          : "bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400"
                      }`}
                    >
                      {coupon.used ? "Used" : "Available"}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-muted-foreground">
                    {coupon.used_by ? coupon.used_by.slice(0, 8) + "..." : "-"}
                  </td>
                  <td className="px-4 py-3 text-muted-foreground">
                    {coupon.used_at
                      ? new Date(coupon.used_at).toLocaleDateString()
                      : new Date(coupon.created_at).toLocaleDateString()}
                  </td>
                  <td className="px-4 py-3 text-right">
                    {!coupon.used && (
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => handleDelete(coupon.id)}
                        className="text-red-500 hover:text-red-700"
                      >
                        Delete
                      </Button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
