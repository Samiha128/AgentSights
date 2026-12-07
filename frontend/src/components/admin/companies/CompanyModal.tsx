"use client";

import { useState, useEffect } from "react";
import { Button, Modal } from "@/components/ui";

interface CompanyModalProps {
  company: any;
  onClose: () => void;
  onSave: (data: any) => void;
}

const INPUT_CLASS =
  "h-11 w-full rounded-xl border border-white/10 bg-white/[0.035] px-4 text-[14px] text-white transition-all placeholder:text-slate-500 hover:border-white/20 focus:border-[#8b85ff]/70 focus:bg-white/[0.05] focus:outline-none focus:ring-4 focus:ring-[#635bff]/15";
const LABEL_CLASS = "mb-2 block text-[13px] font-medium text-slate-300";

export default function CompanyModal({
  company,
  onClose,
  onSave,
}: CompanyModalProps) {
  const [formData, setFormData] = useState({
    name: "",
    industry: "",
    address: "",
    phone_number: "",
    purpose: "",
  });

  useEffect(() => {
    if (company) {
      setFormData({
        name: company.name || "",
        industry: company.industry || "",
        address: company.address || "",
        phone_number: company.phone_number || company.phone || "",
        purpose: company.purpose || "",
      });
    }
  }, [company]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSave(formData);
  };

  return (
    <Modal
      open
      onClose={onClose}
      title={company ? "Edit Company" : "Add New Company"}
      description="Update the company details used across the workspace."
      size="lg"
      footer={
        <div className="flex justify-end gap-3">
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" form="company-form">
            {company ? "Save Changes" : "Add Company"}
          </Button>
        </div>
      }
    >
      <form id="company-form" onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className={LABEL_CLASS} htmlFor="company-name">
            Company Name *
          </label>
          <input
            id="company-name"
            type="text"
            required
            value={formData.name}
            onChange={(e) =>
              setFormData({ ...formData, name: e.target.value })
            }
            className={INPUT_CLASS}
            placeholder="Enter company name"
          />
        </div>

        <div>
          <label className={LABEL_CLASS} htmlFor="company-industry">
            Industry
          </label>
          <input
            id="company-industry"
            type="text"
            value={formData.industry}
            onChange={(e) =>
              setFormData({ ...formData, industry: e.target.value })
            }
            className={INPUT_CLASS}
            placeholder="e.g., Technology, Finance, Healthcare"
          />
        </div>

        <div>
          <label className={LABEL_CLASS} htmlFor="company-phone">
            Phone Number
          </label>
          <input
            id="company-phone"
            type="tel"
            value={formData.phone_number}
            onChange={(e) =>
              setFormData({ ...formData, phone_number: e.target.value })
            }
            className={INPUT_CLASS}
            placeholder="+1 (555) 123-4567"
          />
        </div>

        <div>
          <label className={LABEL_CLASS} htmlFor="company-address">
            Address
          </label>
          <input
            id="company-address"
            type="text"
            value={formData.address}
            onChange={(e) =>
              setFormData({ ...formData, address: e.target.value })
            }
            className={INPUT_CLASS}
            placeholder="Company address"
          />
        </div>

        <div>
          <label className={LABEL_CLASS} htmlFor="company-purpose">
            Purpose
          </label>
          <textarea
            id="company-purpose"
            value={formData.purpose}
            onChange={(e) =>
              setFormData({ ...formData, purpose: e.target.value })
            }
            rows={3}
            className={`${INPUT_CLASS} h-auto py-3`}
            placeholder="Company purpose or description"
          />
        </div>
      </form>
    </Modal>
  );
}
