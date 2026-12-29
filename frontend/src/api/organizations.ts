import api from "./client";

export interface Organization {
  id: string;
  name: string;
  slug: string;
}

export interface OrganizationCreate {
  name: string;
}

export const getOrganizations = async (): Promise<Organization[]> => {
  const response = await api.get<Organization[]>("/api/v1/organizations/");
  return response.data;
};

export const createOrganization = async (
  data: OrganizationCreate
): Promise<Organization> => {
  const response = await api.post<Organization>(
    "/api/v1/organizations/",
    data
  );
  return response.data;
};

export const getOrganizationMembership = async (
  organizationId: string
) => {
  const response = await api.get(
    `/api/v1/organizations/${organizationId}/membership`
  );
  return response.data;
};