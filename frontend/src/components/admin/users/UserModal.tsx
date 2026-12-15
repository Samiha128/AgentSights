"use client";

import { useState, useEffect } from "react";
import { Button, CustomSelect, Modal } from "@/components/ui";
import { companiesApi, usersApi } from "@/lib/api";

interface UserModalProps {
  user: any;
  onClose: () => void;
  onSave: (data: any) => void;
  saving?: boolean;
}

const INPUT_CLASS =
  "h-11 w-full rounded-xl border border-white/10 bg-white/[0.035] px-4 text-[14px] text-white transition-all placeholder:text-slate-500 hover:border-white/20 focus:border-[#8b85ff]/70 focus:bg-white/[0.05] focus:outline-none focus:ring-4 focus:ring-[#635bff]/15";
const LABEL_CLASS = "mb-2 block text-[13px] font-medium text-slate-300";

export default function UserModal({
  user,
  onClose,
  onSave,
  saving = false,
}: UserModalProps) {
  const [formData, setFormData] = useState({
    username: "",
    email: "",
    password: "",
    first_name: "",
    last_name: "",
    phone: "",
    role: "agent",
    company: "",
    reporting_to: "",
    is_active: true,
  });
  const [companies, setCompanies] = useState<any[]>([]);
  const [heads, setHeads] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchDropdownData();
  }, []);

  useEffect(() => {
    if (user) {
      setFormData({
        username: user.username || "",
        email: user.email || "",
        password: "",
        first_name: user.first_name || "",
        last_name: user.last_name || "",
        phone: user.phone || "",
        role: user.role || "agent",
        company: user.company ? String(user.company) : "",
        reporting_to: user.reporting_to ? String(user.reporting_to) : "",
        is_active: user.is_active ?? true,
      });
    }
  }, [user]);

  const fetchDropdownData = async () => {
    try {
      const [companiesResponse, headsResponse] = await Promise.all([
        companiesApi.getAllCompanies(),
        usersApi.getAllUsers("head_of_department"),
      ]);
      setCompanies(companiesResponse.data || []);
      setHeads(headsResponse.data || []);
    } catch (error) {
      console.error("Failed to fetch dropdown data:", error);
    } finally {
      setLoading(false);
    }
  };

  // When a manager is selected, auto-fill the company field.
  const handleManagerChange = (value: string) => {
    const selectedHead = heads.find((h) => h.id.toString() === value);
    const updates: any = { reporting_to: value };
    if (selectedHead?.company) {
      updates.company = selectedHead.company.toString();
    }
    setFormData((prev) => ({ ...prev, ...updates }));
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSave(formData);
  };

  const companyOptions = companies.map((company) => ({
    value: company.id.toString(),
    label: company.name,
  }));

  const headOptions = heads.map((head) => ({
    value: head.id.toString(),
    label: `${head.first_name} ${head.last_name}`,
  }));

  const roleOptions = [
    { value: "admin", label: "Admin" },
    { value: "head_of_department", label: "Head of Department" },
    { value: "agent", label: "Agent" },
  ];

  return (
    <Modal
      open
      onClose={onClose}
      title={user ? "Edit User" : "Add New User"}
      description="Set the user's role, company, and reporting line."
      size="lg"
      footer={
        <div className="flex justify-end gap-3">
          <Button variant="secondary" onClick={onClose} disabled={saving}>
            Cancel
          </Button>
          <Button type="submit" form="user-form" disabled={saving}>
            {saving ? "Saving…" : user ? "Save Changes" : "Add User"}
          </Button>
        </div>
      }
    >
      <form id="user-form" onSubmit={handleSubmit} className="space-y-4">
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className={LABEL_CLASS} htmlFor="user-first-name">
              First Name
            </label>
            <input
              id="user-first-name"
              type="text"
              value={formData.first_name}
              onChange={(e) =>
                setFormData({ ...formData, first_name: e.target.value })
              }
              className={INPUT_CLASS}
              placeholder="John"
            />
          </div>
          <div>
            <label className={LABEL_CLASS} htmlFor="user-last-name">
              Last Name
            </label>
            <input
              id="user-last-name"
              type="text"
              value={formData.last_name}
              onChange={(e) =>
                setFormData({ ...formData, last_name: e.target.value })
              }
              className={INPUT_CLASS}
              placeholder="Doe"
            />
          </div>
        </div>

        <div>
          <label className={LABEL_CLASS} htmlFor="user-username">
            Username *
          </label>
          <input
            id="user-username"
            type="text"
            required
            value={formData.username}
            onChange={(e) =>
              setFormData({ ...formData, username: e.target.value })
            }
            className={INPUT_CLASS}
            placeholder="johndoe"
          />
        </div>

        <div>
          <label className={LABEL_CLASS} htmlFor="user-email">
            Email *
          </label>
          <input
            id="user-email"
            type="email"
            required
            value={formData.email}
            onChange={(e) =>
              setFormData({ ...formData, email: e.target.value })
            }
            className={INPUT_CLASS}
            placeholder="john@company.com"
          />
        </div>

        {!user && (
          <div>
            <label className={LABEL_CLASS} htmlFor="user-password">
              Password *
            </label>
            <input
              id="user-password"
              type="password"
              required
              value={formData.password}
              onChange={(e) =>
                setFormData({ ...formData, password: e.target.value })
              }
              className={INPUT_CLASS}
              placeholder="Minimum 8 characters"
              minLength={8}
            />
          </div>
        )}

        <div>
          <label className={LABEL_CLASS} htmlFor="user-phone">
            Phone
          </label>
          <input
            id="user-phone"
            type="tel"
            value={formData.phone}
            onChange={(e) =>
              setFormData({ ...formData, phone: e.target.value })
            }
            className={INPUT_CLASS}
            placeholder="+1 (555) 123-4567"
          />
        </div>

        <div>
          <label className={LABEL_CLASS} htmlFor="user-role">
            Role *
          </label>
          <CustomSelect
            aria-label="Role"
            options={roleOptions}
            value={formData.role}
            onChange={(value) =>
              setFormData({
                ...formData,
                role: value,
                reporting_to: "",
                company: "",
              })
            }
            placeholder="Select a role"
          />
        </div>

        {formData.role === "head_of_department" && (
          <div>
            <label className={LABEL_CLASS} htmlFor="user-company">
              Company *
            </label>
            <CustomSelect
              aria-label="Company"
              options={companyOptions}
              value={formData.company}
              onChange={(value) =>
                setFormData({ ...formData, company: value })
              }
              placeholder="Select a company"
            />
          </div>
        )}

        {formData.role === "agent" && (
          <>
            <div>
              <label className={LABEL_CLASS} htmlFor="user-manager">
                Manager (Head of Department) *
              </label>
              <CustomSelect
                aria-label="Manager"
                options={headOptions}
                value={formData.reporting_to}
                onChange={handleManagerChange}
                placeholder="Select a manager"
              />
            </div>
            <div>
              <label className={LABEL_CLASS} htmlFor="user-agent-company">
                Company *
              </label>
              <CustomSelect
                aria-label="Company"
                options={companyOptions}
                value={formData.company}
                onChange={(value) =>
                  setFormData({ ...formData, company: value })
                }
                placeholder={
                  formData.reporting_to
                    ? "Auto-filled from manager"
                    : "Select manager first"
                }
              />
            </div>
          </>
        )}

        {loading && (
          <p className="text-xs text-slate-500">Loading options…</p>
        )}

        <div className="flex items-center gap-3 py-2">
          <input
            type="checkbox"
            id="is_active"
            checked={formData.is_active}
            onChange={(e) =>
              setFormData({ ...formData, is_active: e.target.checked })
            }
            className="styled-checkbox"
          />
          <label
            htmlFor="is_active"
            className="text-sm font-medium text-slate-300"
          >
            Active User
          </label>
        </div>
      </form>
    </Modal>
  );
}
