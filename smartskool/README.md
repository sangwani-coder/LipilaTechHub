# Smart Skool API's
These API'S allows frontend clients to communicate with the smartskool backend.

### **Summary Table**

| API | Endpoint | Description |
| --- | --- | --- |
| **Status** | `GET /status/` | Checks the status of the API. |
| **Retrieve Classrooms** | `GET /class-management//` | Retrieves all classrooms belonging to a school. |
| **Add Classroom** | `POST /class-management//create` | Creates a new classroom for a school. |
| **Update Classroom** | `PUT /class-management//update` | Updates an existing classroom matching pk. |
| **Signup** | `POST /signup/` | Registers a new user and a school. |
| **Login** | `POST /login/` | Authenticates a user for a school. |
| **Assign User** | `POST /assign-user-to-school/` | Assigns a user to a school with a role. |