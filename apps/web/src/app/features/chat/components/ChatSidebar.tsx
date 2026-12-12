import { Button } from "@/app/shared/components/button/Button";
import { Divider } from "@/app/shared/components/divider/Divider";

export const ChatSidebar = () => {
  return (
    <section>
      <section>
        <Button icon="plus" variant="ghost" iconRight>
          New conversation
        </Button>
        Search bar will go here
      </section>

      <Divider />
    </section>
  );
};
