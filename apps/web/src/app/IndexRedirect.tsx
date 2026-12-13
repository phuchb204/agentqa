import { useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "@tanstack/react-router";

import { useApi } from "../api/context";
import { LoadingView } from "../components/States";

export function IndexRedirect() {
  const api = useApi();
  const navigate = useNavigate();
  const query = useQuery({ queryKey: ["workspaces"], queryFn: () => api.listWorkspaces() });
  useEffect(() => {
    if (query.data && query.data.length > 0) {
      void navigate({
        to: "/w/$workspaceId",
        params: { workspaceId: query.data[0].id },
        replace: true,
      });
    }
  }, [navigate, query.data]);
  return <LoadingView label="Đang chọn workspace" />;
}
