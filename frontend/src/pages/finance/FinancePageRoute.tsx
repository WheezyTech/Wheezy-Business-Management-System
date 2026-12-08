import type { ComponentType } from "react";
import { useOutletContext } from "react-router-dom";

interface Props {
  page: ComponentType<{ companyId: string }>;
}

export default function FinancePageRoute({ page: Page }: Props) {
  const activeCompanyId = useOutletContext<string>();
  return <Page companyId={activeCompanyId} />;
}
