import styles from "./Divider.module.scss";

interface DividerProps {
  height?: string;
}

export const Divider = ({ height = "3px" }: DividerProps) => {
  return (
    <div
      className={styles.divider}
      style={{ "--divider-height": height } as React.CSSProperties}
    />
  );
};
