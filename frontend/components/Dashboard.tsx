import type { AnalyzeResponse } from "@/lib/types";
import UserInfoCard from "./UserInfoCard";
import SkillCard from "./SkillCard";
import TechStackGrid from "./TechStackGrid";
import SummaryCard from "./SummaryCard";
import TokenUsageCard from "./TokenUsageCard";

interface DashboardProps {
  data: AnalyzeResponse;
}

export default function Dashboard({ data }: DashboardProps) {
  return (
    <div className="w-full max-w-5xl mx-auto grid grid-cols-1 md:grid-cols-2 gap-5">
      <UserInfoCard user={data.user} repo={data.repo} />
      <SkillCard skills={data.analysis.skill_card} />
      <TechStackGrid techStack={data.analysis.tech_stack} languages={data.languages} />
      <SummaryCard summary={data.analysis.summary} />
      <TokenUsageCard usage={data.token_usage} />
    </div>
  );
}
