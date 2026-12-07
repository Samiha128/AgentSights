export async function mockLogin(username: string, password: string) {
  // Simulate backend processing time
  await new Promise((resolve) => setTimeout(resolve, 1000));

  // Fake credentials
  if (username === "admin" && password === "123456") {
    return {
      data: {
        user: {
          id: 1,
          username: "admin",
          email: "admin@test.com",
          first_name: "Admin",
          last_name: "User",
          role: "admin" as const,
        },
      },
    };
  }
  // Agent
  if (username === "agent" && password === "agent123") {
    return { data: { user: { id: 2, username: "agent", email: "agent@test.com",
      first_name: "Alex", last_name: "Rivera", role: "agent" as const } } };
  }
  // Head of Department
  if (username === "head" && password === "head123") {
    return { data: { user: { id: 3, username: "head", email: "head@test.com",
      first_name: "Jordan", last_name: "Lee", role: "head_of_department" as const } } };
  }

  // Fake error response
  throw new Error("Invalid username or password");
}