"use client";

import { useState, useEffect, useCallback } from "react";
import {
  CompaniesHeader,
  CompaniesStats,
  CompaniesFilters,
  CompaniesTable,
  CompanyModal,
} from "@/components/admin/companies";
import { companiesApi } from "@/lib/api";
import { errorMessage } from "@/lib/mappers";
import ErrorPanel from "@/components/ui/ErrorPanel";
import { useToast, ConfirmDialog } from "@/components/ui";

export default function CompaniesPage() {
  const toast = useToast();
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedCompany, setSelectedCompany] = useState<any>(null);
  const [showModal, setShowModal] = useState(false);
  const [companies, setCompanies] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState<{
    open: boolean;
    companyId: number | null;
  }>({
    open: false,
    companyId: null,
  });

  const fetchCompanies = useCallback(async () => {
    try {
      setLoading(true);
      setLoadError(null);
      setCompanies(await companiesApi.listAll() as any[]);
    } catch (error) {
      setLoadError(errorMessage(error));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchCompanies();
  }, [fetchCompanies]);

  const filteredCompanies = companies.filter((company) => {
    const matchesSearch =
      company.name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      company.industry?.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesSearch;
  });

  const handleAddCompany = () => {
    setSelectedCompany(null);
    setShowModal(true);
  };

  const handleEditCompany = (company: any) => {
    setSelectedCompany(company);
    setShowModal(true);
  };

  const handleDeleteCompany = (id: number) => {
    setConfirmDelete({ open: true, companyId: id });
  };

  const executeDeleteCompany = async () => {
    const id = confirmDelete.companyId;
    setConfirmDelete({ open: false, companyId: null });
    if (!id) return;

    try {
      await companiesApi.deleteCompany(id);
      toast.success("Company deleted successfully");
      await fetchCompanies();
    } catch (error) {
      toast.error(errorMessage(error, "Failed to delete company"));
    }
  };

  const handleSaveCompany = async (companyData: any) => {
    try {
      if (selectedCompany) {
        await companiesApi.updateCompany(selectedCompany.id, companyData);
      } else {
        await companiesApi.createCompany(companyData);
      }
      setShowModal(false);
      toast.success(
        selectedCompany
          ? "Company updated successfully"
          : "Company created successfully",
      );
      await fetchCompanies();
    } catch (error) {
      toast.error(errorMessage(error, "Failed to save company"));
    }
  };

  if (loadError) {
    return <ErrorPanel message={loadError} onRetry={fetchCompanies} />;
  }

  const stats = {
    total: companies.length,
    totalEmployees: companies.reduce((sum, c) => sum + (c.employees || 0), 0),
  };

  if (loading) {
    return (
      <div className="space-y-6" aria-busy="true" aria-label="Loading companies">
        <div className="h-9 w-64 animate-pulse rounded-lg bg-white/[0.05]" />
        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
          <div className="h-[150px] animate-pulse rounded-2xl border border-white/[0.06] bg-white/[0.03]" />
          <div className="h-[150px] animate-pulse rounded-2xl border border-white/[0.06] bg-white/[0.03]" />
        </div>
        <div className="h-[420px] animate-pulse rounded-2xl border border-white/[0.06] bg-white/[0.03]" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <CompaniesHeader onAddCompany={handleAddCompany} />

      <CompaniesStats
        total={stats.total}
        totalEmployees={stats.totalEmployees}
      />

      <CompaniesFilters
        searchQuery={searchQuery}
        setSearchQuery={setSearchQuery}
      />

      <CompaniesTable
        companies={filteredCompanies}
        onEdit={handleEditCompany}
        onDelete={handleDeleteCompany}
      />

      {showModal && (
        <CompanyModal
          company={selectedCompany}
          onClose={() => setShowModal(false)}
          onSave={handleSaveCompany}
        />
      )}

      <ConfirmDialog
        open={confirmDelete.open}
        title="Delete Company"
        message="This action cannot be undone. The company and all associated data will be permanently removed."
        confirmLabel="Delete Company"
        variant="danger"
        onConfirm={executeDeleteCompany}
        onClose={() => setConfirmDelete({ open: false, companyId: null })}
      />
    </div>
  );
}
