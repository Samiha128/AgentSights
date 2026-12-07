"use client";

import { useState, useEffect, useCallback, useRef } from "react";
import {
  UsersHeader,
  UsersStats,
  UsersFilters,
  UsersTable,
  UserModal,
} from "@/components/admin/users";
import { usersApi } from "@/lib/api";
import { DEMO_COMPANIES, DEMO_USERS } from "@/lib/demoData";
import { useAuthStore } from "@/store/authStore";
import { useToast, ConfirmDialog } from "@/components/ui";

export default function UsersPage() {
  const { user: currentUser } = useAuthStore();
  const toast = useToast();
  const [searchQuery, setSearchQuery] = useState("");
  const [filterRole, setFilterRole] = useState<string>("all");
  const [selectedUser, setSelectedUser] = useState<any>(null);
  const [showModal, setShowModal] = useState(false);
  const [users, setUsers] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [isDemo, setIsDemo] = useState(false);
  const isDemoRef = useRef(false);
  const [savingUser, setSavingUser] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState<{
    open: boolean;
    userId: number | null;
  }>({
    open: false,
    userId: null,
  });

  // Fetch users from backend; fall back to demo data when it is unreachable.
  const fetchUsers = useCallback(async () => {
    try {
      setLoading(true);
      const response = await usersApi.getAllUsers(
        filterRole === "all" ? undefined : filterRole,
      );
      setUsers(response.data || []);
      isDemoRef.current = false;
      setIsDemo(false);
    } catch (error) {
      console.error("Failed to fetch users:", error);
      isDemoRef.current = true;
      setIsDemo(true);
      setUsers((prev) => (prev.length > 0 ? prev : DEMO_USERS));
    } finally {
      setLoading(false);
    }
  }, [filterRole]);

  useEffect(() => {
    fetchUsers();
  }, [fetchUsers]);

  const filteredUsers = users.filter((user) => {
    if (currentUser && user.id === currentUser.id) return false;

    const matchesRole =
      filterRole === "all" || user.role === filterRole;
    if (!matchesRole) return false;

    const matchesSearch =
      user.first_name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      user.last_name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      user.email?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      user.username?.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesSearch;
  });

  const handleAddUser = () => {
    setSelectedUser(null);
    setShowModal(true);
  };

  const handleEditUser = (user: any) => {
    setSelectedUser(user);
    setShowModal(true);
  };

  const handleDeleteUser = async (id: number) => {
    if (currentUser && id === currentUser.id) {
      toast.warning("You cannot delete your own account!");
      return;
    }
    setConfirmDelete({ open: true, userId: id });
  };

  const executeDeleteUser = async () => {
    const id = confirmDelete.userId;
    setConfirmDelete({ open: false, userId: null });
    if (!id) return;

    if (isDemoRef.current) {
      setUsers((prev) => prev.filter((user) => user.id !== id));
      toast.success("User deleted successfully (demo)");
      return;
    }

    try {
      await usersApi.deleteUser(id);
      toast.success("User deleted successfully");
      await fetchUsers();
    } catch (error) {
      console.error("Failed to delete user:", error);
      toast.error("Failed to delete user");
    }
  };

  const handleSaveUser = async (userData: any) => {
    if (isDemoRef.current) {
      const companyName =
        DEMO_COMPANIES.find(
          (company) => company.id.toString() === String(userData.company),
        )?.name || "";
      const manager = DEMO_USERS.find(
        (candidate) =>
          candidate.id.toString() === String(userData.reporting_to),
      );

      if (selectedUser) {
        setUsers((prev) =>
          prev.map((user) =>
            user.id === selectedUser.id
              ? {
                  ...user,
                  ...userData,
                  company: companyName || user.company,
                  reporting_to: manager
                    ? `${manager.first_name} ${manager.last_name}`
                    : user.reporting_to,
                }
              : user,
          ),
        );
      } else {
        const firstName = userData.first_name || "New";
        const lastName = userData.last_name || "User";
        setUsers((prev) => [
          ...prev,
          {
            id: Date.now(),
            username: userData.username,
            email: userData.email,
            first_name: firstName,
            last_name: lastName,
            phone: userData.phone || "",
            role: userData.role,
            company: companyName || "Unassigned",
            reporting_to: manager
              ? `${manager.first_name} ${manager.last_name}`
              : undefined,
            is_active: userData.is_active,
            created_at: new Date().toISOString(),
          },
        ]);
      }
      setShowModal(false);
      toast.success(
        selectedUser
          ? "User updated successfully (demo)"
          : "User created successfully (demo)",
      );
      return;
    }

    setSavingUser(true);
    try {
      const processedData = {
        ...userData,
        company: userData.company ? parseInt(userData.company) : null,
        reporting_to: userData.reporting_to
          ? parseInt(userData.reporting_to)
          : null,
      };

      if (selectedUser) {
        await usersApi.updateUser(selectedUser.id, processedData);
      } else if (userData.role === "agent") {
        await usersApi.createAgent(processedData);
      } else if (userData.role === "head_of_department") {
        await usersApi.createHead(processedData);
      } else {
        throw new Error("Cannot create admin users from this interface");
      }
      setShowModal(false);
      toast.success(
        selectedUser
          ? "User updated successfully"
          : "User created successfully",
      );
      await fetchUsers();
    } catch (error) {
      console.error("Failed to save user:", error);
      toast.error("Failed to save user");
    } finally {
      setSavingUser(false);
    }
  };

  const stats = {
    total: users.length,
    admins: users.filter((u) => u.role === "admin").length,
    heads: users.filter((u) => u.role === "head_of_department").length,
    agents: users.filter((u) => u.role === "agent").length,
    active: users.filter((u) => u.is_active).length,
  };

  if (loading) {
    return (
      <div className="space-y-6" aria-busy="true" aria-label="Loading users">
        <div className="h-9 w-56 animate-pulse rounded-lg bg-white/[0.05]" />
        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
          {[0, 1, 2, 3, 4].map((i) => (
            <div
              key={i}
              className="h-[150px] animate-pulse rounded-2xl border border-white/[0.06] bg-white/[0.03]"
            />
          ))}
        </div>
        <div className="h-[420px] animate-pulse rounded-2xl border border-white/[0.06] bg-white/[0.03]" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <UsersHeader onAddUser={handleAddUser} isDemo={isDemo} />

      <UsersStats
        total={stats.total}
        admins={stats.admins}
        heads={stats.heads}
        agents={stats.agents}
        active={stats.active}
      />

      <UsersFilters
        searchQuery={searchQuery}
        setSearchQuery={setSearchQuery}
        filterRole={filterRole}
        setFilterRole={setFilterRole}
      />

      <UsersTable
        users={filteredUsers}
        currentUserId={currentUser?.id}
        onEdit={handleEditUser}
        onDelete={handleDeleteUser}
      />

      {showModal && (
        <UserModal
          user={selectedUser}
          onClose={() => setShowModal(false)}
          onSave={handleSaveUser}
          saving={savingUser}
        />
      )}

      <ConfirmDialog
        open={confirmDelete.open}
        title="Delete User"
        message="This action cannot be undone. The user will be permanently removed from the system."
        confirmLabel="Delete User"
        variant="danger"
        onConfirm={executeDeleteUser}
        onClose={() => setConfirmDelete({ open: false, userId: null })}
      />
    </div>
  );
}
