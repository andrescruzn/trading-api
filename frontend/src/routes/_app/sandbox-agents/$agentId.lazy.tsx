import { createLazyFileRoute } from '@tanstack/react-router';

export const Route = createLazyFileRoute('/_app/sandbox-agents/$agentId')({
	component: RouteComponent,
});

function RouteComponent() {
	return <div>Hello "/_app/sandbox-agents/$agentId"!</div>;
}
