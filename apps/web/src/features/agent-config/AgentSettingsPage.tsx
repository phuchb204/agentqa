import { CommandsManager } from "./CommandsManager";
import { InstructionsEditor } from "./InstructionsEditor";
import { McpServersManager } from "./McpServersManager";
import { PermissionsMatrix } from "./PermissionsMatrix";
import { ProfilesManager } from "./ProfilesManager";
import { SkillsManager } from "./SkillsManager";

export function AgentSkillsTab({
  workspaceId,
  canManage,
}: {
  workspaceId: string;
  canManage: boolean;
}) {
  return (
    <div className="stack" data-testid="settings-agent">
      <InstructionsEditor workspaceId={workspaceId} canManage={canManage} />
      <SkillsManager workspaceId={workspaceId} canManage={canManage} />
      <ProfilesManager workspaceId={workspaceId} canManage={canManage} />
      <CommandsManager workspaceId={workspaceId} canManage={canManage} />
    </div>
  );
}

export function McpPermissionsTab({
  workspaceId,
  canManage,
}: {
  workspaceId: string;
  canManage: boolean;
}) {
  return (
    <div className="stack" data-testid="settings-mcp">
      <McpServersManager workspaceId={workspaceId} canManage={canManage} />
      <PermissionsMatrix workspaceId={workspaceId} canManage={canManage} />
    </div>
  );
}
