import axios, { AxiosInstance } from "axios";
import { withServerMessage } from "./errors";

export const apiClient: AxiosInstance = axios.create({
  baseURL: "/api/backend",
  headers: {
    "Content-Type": "application/json",
    Accept: "application/json",
  },
  timeout: 15000,
  withCredentials: true,
});

apiClient.interceptors.response.use((response) => response, withServerMessage);
