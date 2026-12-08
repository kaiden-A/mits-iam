"use client";

import { keepPreviousData, useQuery } from "@tanstack/react-query";

import { apiGet } from "@/lib/api-client";
import type {
  App,
  AppList,
  AppSetup,
  AuditList,
  Me,
  Meta,
  RoleList,
  User,
  UserList,
} from "@/lib/types";

export function useMe() {
  return useQuery({
    queryKey: ["me"],
    queryFn: () => apiGet<Me>("/api/auth/me"),
    staleTime: 30_000,
    retry: 1,
  });
}

export function useMeta() {
  return useQuery({
    queryKey: ["meta"],
    queryFn: () => apiGet<Meta>("/api/meta"),
    staleTime: 60_000,
  });
}

export function useUsers(query: string, offset: number, limit: number) {
  return useQuery({
    queryKey: ["users", query, offset, limit],
    queryFn: () =>
      apiGet<UserList>(
        `/api/users?q=${encodeURIComponent(query)}&offset=${offset}&limit=${limit}`,
      ),
    placeholderData: keepPreviousData,
    staleTime: 15_000,
  });
}

export function useUser(id: string) {
  return useQuery({
    queryKey: ["user", id],
    queryFn: () => apiGet<User>(`/api/users/${id}`),
    staleTime: 10_000,
    enabled: Boolean(id),
  });
}

export function useRoles() {
  return useQuery({
    queryKey: ["roles"],
    queryFn: () => apiGet<RoleList>("/api/roles"),
    staleTime: 30_000,
  });
}

export function useApps(enabled = true) {
  return useQuery({
    queryKey: ["apps"],
    queryFn: () => apiGet<AppList>("/api/apps"),
    staleTime: 30_000,
    enabled,
  });
}

export function useApp(id: string) {
  return useQuery({
    queryKey: ["app", id],
    queryFn: () => apiGet<App>(`/api/apps/${id}`),
    enabled: Boolean(id),
  });
}

export function useAppSetup(id: string, enabled = true) {
  return useQuery({
    queryKey: ["app-setup", id],
    queryFn: () => apiGet<AppSetup>(`/api/apps/${id}/setup`),
    enabled: Boolean(id) && enabled,
  });
}

export function useAudit(offset: number, limit: number, enabled = true) {
  return useQuery({
    queryKey: ["audit", offset, limit],
    queryFn: () => apiGet<AuditList>(`/api/audit?offset=${offset}&limit=${limit}`),
    placeholderData: keepPreviousData,
    staleTime: 15_000,
    enabled,
  });
}
