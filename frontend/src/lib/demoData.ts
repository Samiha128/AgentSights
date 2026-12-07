export interface DemoCompany {
  id: number;
  name: string;
  industry: string;
  address: string;
  phone: string;
  phone_number: string;
  purpose: string;
  employees: number;
  created_at: string;
  status: "active" | "inactive";
}

export const DEMO_COMPANIES: DemoCompany[] = [
  {
    id: 1,
    name: "Northwind Support",
    industry: "Technology",
    address: "Seattle, WA",
    phone: "+1 (206) 555-0180",
    phone_number: "+1 (206) 555-0180",
    purpose: "Customer experience for cloud tools",
    employees: 18,
    created_at: "2024-01-12",
    status: "active",
  },
  {
    id: 2,
    name: "Meridian Health",
    industry: "Healthcare",
    address: "Boston, MA",
    phone: "+1 (617) 555-0142",
    phone_number: "+1 (617) 555-0142",
    purpose: "Patient support and appointment care",
    employees: 12,
    created_at: "2024-02-03",
    status: "active",
  },
  {
    id: 3,
    name: "Aurora Financial",
    industry: "Finance",
    address: "New York, NY",
    phone: "+1 (212) 555-0119",
    phone_number: "+1 (212) 555-0119",
    purpose: "Banking and payment assistance",
    employees: 9,
    created_at: "2024-02-21",
    status: "active",
  },
  {
    id: 4,
    name: "Cedar Retail",
    industry: "Retail",
    address: "Austin, TX",
    phone: "+1 (512) 555-0177",
    phone_number: "+1 (512) 555-0177",
    purpose: "Online orders and returns",
    employees: 14,
    created_at: "2024-03-08",
    status: "active",
  },
  {
    id: 5,
    name: "Pacific Logistics",
    industry: "Logistics",
    address: "Portland, OR",
    phone: "+1 (503) 555-0195",
    phone_number: "+1 (503) 555-0195",
    purpose: "Shipment tracking and delivery support",
    employees: 11,
    created_at: "2024-04-16",
    status: "active",
  },
  {
    id: 6,
    name: "Helios Media",
    industry: "Media",
    address: "Chicago, IL",
    phone: "+1 (312) 555-0133",
    phone_number: "+1 (312) 555-0133",
    purpose: "Subscriber and creator services",
    employees: 8,
    created_at: "2024-05-27",
    status: "inactive",
  },
];

export interface DemoUser {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  phone: string;
  role: "admin" | "head_of_department" | "agent";
  company: string;
  reporting_to?: string;
  is_active: boolean;
  created_at: string;
}

const FIRST_NAMES = [
  "Alex",
  "Jordan",
  "Priya",
  "Diego",
  "Emma",
  "Noah",
  "Sofia",
  "Liam",
  "Maya",
  "Omar",
  "Hana",
  "Leo",
  "Nina",
  "Yusuf",
  "Ava",
];
const LAST_NAMES = [
  "Rivera",
  "Lee",
  "Sharma",
  "Morales",
  "Chen",
  "Bennett",
  "Haddad",
  "Connor",
  "Patel",
  "Saidi",
  "Kim",
  "Martin",
  "Owusu",
  "Silva",
  "Novak",
];

export const DEMO_USERS: DemoUser[] = Array.from({ length: 84 }, (_, i) => {
  const role =
    i < 14 ? "admin" : i < 23 ? "head_of_department" : "agent";
  const firstName = FIRST_NAMES[i % FIRST_NAMES.length];
  const lastName = LAST_NAMES[(i * 4) % LAST_NAMES.length];
  const headIndex = 14 + (i % 9);
  const managerName = `${FIRST_NAMES[headIndex % FIRST_NAMES.length]} ${
    LAST_NAMES[(headIndex * 4) % LAST_NAMES.length]
  }`;

  return {
    id: i + 2,
    username: `${firstName.toLowerCase()}.${lastName.toLowerCase()}${i + 2}`,
    email: `${firstName.toLowerCase()}.${lastName.toLowerCase()}${i + 2}@agentsights.demo`,
    first_name: firstName,
    last_name: lastName,
    phone: `+1 (555) ${String(100 + (i % 900)).padStart(3, "0")}-${String(
      1000 + i * 7,
    ).slice(-4)}`,
    role,
    company: DEMO_COMPANIES[i % DEMO_COMPANIES.length].name,
    reporting_to: role === "agent" ? managerName : undefined,
    is_active: i % 11 !== 0,
    created_at: `2024-${String((i % 12) + 1).padStart(2, "0")}-${String(
      (i % 27) + 1,
    ).padStart(2, "0")}`,
  };
});

export interface DemoCall {
  id: number;
  agent_id: number;
  agent_name: string;
  agent_username: string;
  call_date: string;
  duration: number;
  sentiment: "positive" | "neutral" | "negative";
  status: "analyzed" | "pending" | "failed";
  score: number;
  behavioral_score: number;
  predicted_csat: number | null;
  predicted_csat_label: string | null;
}

const DEMO_AGENTS = DEMO_USERS.filter((user) => user.role === "agent").slice(
  0,
  8,
);

export const DEMO_CALLS: DemoCall[] = DEMO_AGENTS.map((agent, index) => ({
  id: index + 1,
  agent_id: agent.id,
  agent_name: `${agent.first_name} ${agent.last_name}`,
  agent_username: agent.username,
  call_date: `2024-${String((index % 12) + 1).padStart(2, "0")}-${String(
    (index % 27) + 1,
  ).padStart(2, "0")}T10:30:00Z`,
  duration: 180 + index * 27,
  sentiment:
    index % 5 === 0
      ? "negative"
      : index % 3 === 0
        ? "neutral"
        : "positive",
  status: index === 7 ? "pending" : "analyzed",
  score: 74 + ((index * 7) % 23),
  behavioral_score: 74 + ((index * 7) % 23),
  predicted_csat: index % 4 === 0 ? null : 3.2 + ((index * 3) % 17) / 10,
  predicted_csat_label: index % 4 === 0 ? null : "Predicted CSAT",
}));

export interface DemoAgentReport {
  id: number;
  type: "weekly" | "monthly";
  period: string;
  date: string;
  score: number;
  trend: "up" | "down" | "stable";
  totalCalls: number;
  avgDuration: number;
  strengths: string[];
  improvements: string[];
  recommendations: string[];
  topSkills: { skill: string; score: number }[];
  positivePercent: number;
  negativePercent: number;
  neutralPercent: number;
  topics: { topic: string; count: number }[];
  consistencyScore: number;
  percentile: number;
  csatScore: number;
  summary: string;
  executiveSummary: string;
  rating: string;
  aiGenerated: boolean;
  weeklyScores?: { week: number; label: string; start_date: string; end_date: string; score: number | null; calls: number }[];
}

export const DEMO_AGENT_REPORTS: DemoAgentReport[] = [
  {
    id: 1,
    type: "weekly",
    period: "Apr 15 – Apr 21, 2024",
    date: "2024-04-22",
    score: 86,
    trend: "up",
    totalCalls: 42,
    avgDuration: 284,
    strengths: ["Clear introductions", "Strong empathy", "Complete resolutions"],
    improvements: ["Reduce hold time", "Confirm next steps"],
    recommendations: ["Summarize the resolution before closing the call"],
    topSkills: [
      { skill: "Empathy", score: 91 },
      { skill: "Professionalism", score: 88 },
      { skill: "Problem Solving", score: 84 },
    ],
    positivePercent: 74,
    negativePercent: 8,
    neutralPercent: 18,
    topics: [
      { topic: "Billing", count: 14 },
      { topic: "Account access", count: 9 },
      { topic: "Shipping", count: 6 },
    ],
    consistencyScore: 82,
    percentile: 78,
    csatScore: 4.3,
    summary: "A strong week with improving behavioral scores.",
    executiveSummary:
      "Performance improved across most dimensions. Empathy remains a clear strength while hold time is the main opportunity.",
    rating: "good",
    aiGenerated: true,
  },
  {
    id: 2,
    type: "monthly",
    period: "Mar 1 – Mar 31, 2024",
    date: "2024-04-01",
    score: 81,
    trend: "stable",
    totalCalls: 168,
    avgDuration: 296,
    strengths: ["Consistent tone", "Accurate documentation"],
    improvements: ["Proactive follow-up", "Talk-to-listen balance"],
    recommendations: ["Ask one clarifying question before proposing a fix"],
    topSkills: [
      { skill: "Empathy", score: 86 },
      { skill: "Professionalism", score: 83 },
      { skill: "Problem Solving", score: 79 },
    ],
    positivePercent: 68,
    negativePercent: 11,
    neutralPercent: 21,
    topics: [
      { topic: "Billing", count: 52 },
      { topic: "Returns", count: 31 },
      { topic: "Technical", count: 24 },
    ],
    consistencyScore: 79,
    percentile: 71,
    csatScore: 4.1,
    summary: "Steady performance across the month.",
    executiveSummary:
      "Monthly results were stable. Documentation quality is strong with room to improve proactive follow-up.",
    rating: "good",
    aiGenerated: true,
    weeklyScores: [
      { week: 1, label: "Week 1", start_date: "2024-03-01", end_date: "2024-03-07", score: 78, calls: 41 },
      { week: 2, label: "Week 2", start_date: "2024-03-08", end_date: "2024-03-14", score: 82, calls: 44 },
      { week: 3, label: "Week 3", start_date: "2024-03-15", end_date: "2024-03-21", score: 80, calls: 39 },
      { week: 4, label: "Week 4", start_date: "2024-03-22", end_date: "2024-03-31", score: 84, calls: 44 },
    ],
  },
];

export interface DemoTeamReport {
  id: number;
  agentName: string;
  agentEmail: string;
  type: "weekly" | "monthly";
  period: string;
  date: string;
  overallScore: number;
  totalCalls: number;
  avgCallDuration: string;
  trend: "up" | "down" | "stable";
  strengths: string[];
  improvements: string[];
  topSkills: { skill: string; score: number }[];
}

export const DEMO_TEAM_REPORTS: DemoTeamReport[] = DEMO_AGENTS.map(
  (agent, index) => ({
    id: index + 1,
    agentName: `${agent.first_name} ${agent.last_name}`,
    agentEmail: agent.email,
    type: index % 3 === 0 ? "monthly" : ("weekly" as "weekly" | "monthly"),
    period: "Apr 15 – Apr 21, 2024",
    date: "2024-04-22",
    overallScore: 76 + ((index * 5) % 21),
    totalCalls: 28 + index * 4,
    avgCallDuration: `${4}:${String(12 + index * 3).padStart(2, "0")}`,
    trend: index % 3 === 0 ? "up" : index % 3 === 1 ? "stable" : ("down" as "up" | "down" | "stable"),
    strengths: ["Clear communication", "Strong product knowledge"],
    improvements: ["Reduce silent pauses", "Confirm customer intent"],
    topSkills: [
      { skill: "Empathy", score: 80 + ((index * 3) % 16) },
      { skill: "Professionalism", score: 84 + ((index * 2) % 13) },
      { skill: "Problem Solving", score: 77 + ((index * 4) % 18) },
    ],
  }),
);

export interface DemoTeamMember {
  id: number;
  name: string;
  email: string;
  phone: string;
  joinDate: string;
  totalCalls: number;
  avgScore: number;
  avgCallDuration: string;
  trend: "up" | "down" | "stable";
  status: "active" | "on_break" | "offline";
  performanceData: { month: string; score: number }[];
}

export const DEMO_TEAM_MEMBERS: DemoTeamMember[] = DEMO_AGENTS.map(
  (agent, index) => ({
    id: agent.id,
    name: `${agent.first_name} ${agent.last_name}`,
    email: agent.email,
    phone: agent.phone,
    joinDate: "2024-01-15",
    totalCalls: 28 + index * 4,
    avgScore: 76 + ((index * 5) % 21),
    avgCallDuration: `${4}:${String(12 + index * 3).padStart(2, "0")}`,
    trend:
      index % 3 === 0
        ? "up"
        : index % 3 === 1
          ? "stable"
          : ("down" as "up" | "down" | "stable"),
    status: index % 5 === 0 ? "on_break" : ("active" as "active" | "on_break"),
    performanceData: [
      { month: "Nov", score: 72 + (index % 9) },
      { month: "Dec", score: 75 + (index % 8) },
      { month: "Jan", score: 78 + (index % 7) },
      { month: "Feb", score: 80 + (index % 6) },
      { month: "Mar", score: 82 + (index % 5) },
      { month: "Apr", score: 84 + (index % 4) },
    ],
  }),
);
